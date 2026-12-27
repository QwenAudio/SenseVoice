// funasr_embed.h — host f32 copy of SenseVoice's query embeddings (embed.weight).
#pragma once
#include "ggml.h"
#include <cstring>
#include <vector>

// --wtype f16 exports store this table as F16, f32 and q8_0 exports as F32.
inline std::vector<float> funasr_embed_f32(const ggml_tensor*embed){
  std::vector<float> out((size_t)ggml_nelements(embed));
  if(embed->type==GGML_TYPE_F16){
    ggml_fp16_to_fp32_row((const ggml_fp16_t*)embed->data,out.data(),(int64_t)out.size());
  } else {
    GGML_ASSERT(embed->type==GGML_TYPE_F32);
    memcpy(out.data(),embed->data,out.size()*sizeof(float));
  }
  return out;
}
