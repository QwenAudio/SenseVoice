// Model-free check that the CLI reads F16 and F32 query embeddings alike.
//   query-embed-test <path to llama-funasr-sensevoice>
// Writes a one-layer SenseVoice GGUF that passes each input's largest feature through
// as its token id, then decodes four query rows and one feature frame.
#include "ggml.h"
#include "gguf.h"

#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>

static const int F = 560, D = 8;

static std::string decode_ids(const std::string &cli, ggml_type embed_type) {
    ggml_init_params ip = {(size_t)1024 * 1024, nullptr, false};
    ggml_context *ctx = ggml_init(ip);
    gguf_context *gg = gguf_init_empty();
    gguf_set_val_u32(gg, "sv.output_size", D);
    gguf_set_val_u32(gg, "sv.attention_heads", 2);
    gguf_set_val_u32(gg, "sv.num_blocks", 1);
    gguf_set_val_u32(gg, "sv.tp_blocks", 0);
    gguf_set_val_u32(gg, "sv.kernel_size", 3);
    gguf_set_val_u32(gg, "sv.vocab_size", D);
    const int32_t query[4] = {0, 1, 2, 3};
    gguf_set_arr_data(gg, "sv.query_tokens", GGUF_TYPE_INT32, query, 4);

    auto add = [&](const std::string &name, ggml_type type, int64_t ne0, int64_t ne1) {
        ggml_tensor *t = ggml_new_tensor_2d(ctx, type, ne0, ne1);
        ggml_set_name(t, name.c_str());
        ggml_set_zero(t);
        gguf_add_tensor(gg, t);
        return t;
    };
    auto fill = [](ggml_tensor *t, float value) {
        for (int64_t i = 0; i < ggml_nelements(t); i++) ((float *)t->data)[i] = value;
    };
    auto norm = [&](const std::string &name, int n, float weight) {
        fill(add(name + ".weight", GGML_TYPE_F32, n, 1), weight);
        add(name + ".bias", GGML_TYPE_F32, n, 1);
    };
    auto linear = [&](const std::string &name, int in, int out) {
        ggml_tensor *w = add(name + ".weight", GGML_TYPE_F32, in, out);
        add(name + ".bias", GGML_TYPE_F32, out, 1);
        return w;
    };
    const std::string p = "encoder.encoders0.0.";
    norm(p + "norm1", F, 1.0f);
    float *qkv = (float *)linear(p + "self_attn.linear_q_k_v", F, 3 * D)->data;
    for (int i = 0; i < D; i++) qkv[(2 * D + i) * F + i] = 1.0f;  // value_i = input_i
    linear(p + "self_attn.linear_out", D, D);
    add(p + "self_attn.fsmn_block.weight", GGML_TYPE_F32, D, 3);
    norm(p + "norm2", D, 0.0f);
    linear(p + "feed_forward.w_1", D, D);
    linear(p + "feed_forward.w_2", D, D);
    norm("encoder.after_norm", D, 1.0f);
    norm("encoder.tp_norm", D, 1.0f);
    float *ctc = (float *)linear("ctc.ctc_lo", D, D)->data;
    for (int i = 0; i < D; i++) ctc[i * D + i] = 1.0f;

    std::vector<float> table((size_t)F * 16, 0.0f);
    for (int row = 0; row < 4; row++) table[(size_t)row * F + row + 1] = 10.0f;  // ids 1 2 3 4
    ggml_tensor *embed = add("embed.weight", embed_type, F, 16);
    if (embed_type == GGML_TYPE_F16) {
        ggml_fp32_to_fp16_row(table.data(), (ggml_fp16_t *)embed->data, (int64_t)table.size());
    } else {
        for (size_t i = 0; i < table.size(); i++) ((float *)embed->data)[i] = table[i];
    }
    const bool written = gguf_write_to_file(gg, "query_embed.gguf", false);
    gguf_free(gg);
    ggml_free(ctx);
    if (!written) return "cannot write query_embed.gguf";

    const int32_t shape[2] = {1, F};
    std::vector<float> frame(F, 0.0f);
    frame[5] = 10.0f;  // id 5
    std::ofstream fbank("query_embed.fbank", std::ios::binary);
    fbank.write((const char *)shape, sizeof shape);
    fbank.write((const char *)frame.data(), (std::streamsize)(frame.size() * sizeof(float)));
    fbank.close();

    const std::string command = "\"" + cli + "\" -m query_embed.gguf -f query_embed.fbank > query_embed.txt";
    if (std::system(command.c_str()) != 0) return "CLI failed";
    std::stringstream output;
    output << std::ifstream("query_embed.txt").rdbuf();
    std::string line;
    std::getline(output, line);
    return line;
}

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    int failures = 0;
    for (ggml_type type : {GGML_TYPE_F32, GGML_TYPE_F16}) {
        const std::string ids = decode_ids(argv[1], type);
        if (ids != "1 2 3 4 5 ") {
            fprintf(stderr, "%s embed.weight: expected ids 1 2 3 4 5, got %s\n", ggml_type_name(type), ids.c_str());
            failures++;
        }
    }
    return failures == 0 ? 0 : 1;
}
