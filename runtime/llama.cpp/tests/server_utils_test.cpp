#include "server_utils.h"

#include <iostream>
#include <string>
#include <thread>
#include <vector>

int main() {
    using namespace funasr_server;

    int failures = 0;
#define CHECK(condition)                                                                                \
    do {                                                                                                \
        if (!(condition)) {                                                                             \
            std::cerr << "FAIL line " << __LINE__ << ": " #condition << "\n";                         \
            ++failures;                                                                                 \
        }                                                                                               \
    } while (false)

    CHECK(json_field("{\"type\":\"session.update\"}", "type") == "session.update");
    CHECK(json_field("{\"session\":{\"turn_detection\":{\"type\":\"server_vad\"}}}", "session") ==
          "{\"turn_detection\":{\"type\":\"server_vad\"}}");
    CHECK(json_field("{\"type\":", "type").empty());
    CHECK(json_field("{\"note\":\"\\\"type\\\": fake\"}", "type").empty());
    CHECK(json_field("{\"type\":\"bad\\u12xz\"}", "type").empty());
    CHECK(json_field("{\"session\":{\"items\":[1,2}}", "session").empty());
    CHECK(json_field("{\"type\":\"session.update\"} trailing", "type").empty());
    CHECK(json_field("{\"type\":\"\\ud83d\\ude00\"}", "type") == "\xf0\x9f\x98\x80");

    const auto appended = format_transcription_delta("it_0", "turn", "turn left");
    CHECK(json_field(appended, "type") == "conversation.item.input_audio_transcription.delta");
    CHECK(json_field(appended, "item_id") == "it_0");
    CHECK(json_field(appended, "delta") == " left");
    CHECK(json_field(appended, "transcript") == "turn left");

    const auto revised = format_transcription_delta("it_0", "turn left", "turn right");
    CHECK(json_field(revised, "delta") == "turn right");
    CHECK(json_field(revised, "transcript") == "turn right");

    const auto shortened = format_transcription_delta("it_0", "turn right", "turn");
    CHECK(json_field(shortened, "delta") == "turn");
    CHECK(json_field(shortened, "transcript") == "turn");
    const auto cleared = format_transcription_delta("it_0", "turn right", "");
    CHECK(cleared.find("\"transcript\":\"\"") != std::string::npos);
    CHECK(format_transcription_delta("it_0", "turn right", "turn right").empty());

    std::vector<std::thread> workers;
    for (int i = 0; i < 16; ++i) {
        workers.emplace_back([] {
            for (int j = 0; j < 100; ++j) {
                std::string decoded;
                if (!base64_decode("AQID", decoded) || decoded != std::string("\x01\x02\x03", 3)) {
                    std::terminate();
                }
            }
        });
    }
    for (auto &worker : workers) worker.join();

    std::string invalid_output;
    CHECK(!base64_decode("A===", invalid_output));
    CHECK(!base64_decode("AQI", invalid_output));
    CHECK(format_timestamp(3723004, false) == "01:02:03,004");
    CHECK(format_timestamp(3723004, true) == "01:02:03.004");

    std::vector<TranscriptSegment> segments = {{770, 5980, "hello"}};
    CHECK(format_subtitles(segments, false) ==
          "1\n00:00:00,770 --> 00:00:05,980\nhello\n\n");
    CHECK(format_subtitles(segments, true) ==
          "WEBVTT\n\n00:00:00.770 --> 00:00:05.980\nhello\n\n");
    CHECK(format_verbose_segments(segments) ==
          "{\"id\":0,\"start\":0.77,\"end\":5.98,\"start_ms\":770,\"end_ms\":5980,\"text\":\"hello\"}");

    const auto events = format_sse_events({{0, 100, ""}, {100, 300, "turn"}, {300, 400, ""}, {400, 600, "left"}},
                                          "turn left");
    CHECK(events.size() == 3);
    if (events.size() == 3) {
        CHECK(events[0] == "event: transcript.text.delta\ndata: "
                           "{\"type\":\"transcript.text.delta\",\"delta\":\"turn\"}\n\n");
        CHECK(events[1] == "event: transcript.text.delta\ndata: "
                           "{\"type\":\"transcript.text.delta\",\"delta\":\" left\"}\n\n");
        CHECK(events[2] == "event: transcript.text.done\ndata: "
                           "{\"type\":\"transcript.text.done\",\"text\":\"turn left\"}\n\n");
    }

    const std::vector<TranscriptSegment> tagged = {{1580, 13060, "<|ko|><|NEUTRAL|>하위 &lt;"}};
    CHECK(format_subtitles(tagged, true) ==
          "WEBVTT\n\n00:00:01.580 --> 00:00:13.060\n&lt;|ko|&gt;&lt;|NEUTRAL|&gt;하위 &amp;lt;\n\n");
    CHECK(format_subtitles(tagged, false) ==
          "1\n00:00:01,580 --> 00:00:13,060\n<|ko|><|NEUTRAL|>하위 &lt;\n\n");
    return failures == 0 ? 0 : 1;
}
