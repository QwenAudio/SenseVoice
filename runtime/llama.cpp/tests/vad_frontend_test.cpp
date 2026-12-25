#include "funasr_vad.h"

#include <cstddef>
#include <cstdio>
#include <vector>

// The front end must only use complete 400-sample windows, also for very short audio.
int main() {
    const struct { size_t samples; size_t frames; } cases[] = {
        {0, 0}, {1, 0}, {240, 0}, {241, 0}, {300, 0}, {399, 0}, {400, 1}, {559, 1}, {560, 2}, {16000, 98},
    };
    int failures = 0;
    for (const auto &c : cases) {
        const size_t frames = funasr_vad_impl::fbank80(std::vector<float>(c.samples, 0.1f)).size();
        if (frames != c.frames) {
            std::fprintf(stderr, "%zu samples: expected %zu frames, got %zu\n", c.samples, c.frames, frames);
            ++failures;
        }
    }
    return failures == 0 ? 0 : 1;
}
