// Thin, single-sequence C ABI for the paired Python runner. One instance per process.
// Tested with llama.cpp 1.2.0, build 13368. Tokenization always uses the GGUF vocab.
#include <llama.h>
#include <ggml-backend.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace {
llama_model * weights = nullptr;
llama_context * ctx = nullptr;
llama_batch_ext * batch = nullptr;
const llama_vocab * vocab = nullptr;
int pos = 0;
}

extern "C" {
int atlas_open(const char * file, int bits, int capacity) {
    if (weights) return -1;
    ggml_backend_load_all();
    llama_backend_init();
    auto params = llama_model_default_params();
    params.vocab_only = bits == 0;
    params.n_gpu_layers = bits ? 99 : 0;
    weights = llama_model_load_from_file(file, params);
    if (!weights) return -2;
    vocab = llama_model_get_vocab(weights);
    if (!vocab || llama_vocab_n_tokens(vocab) != 128256) return -3;
    if (!bits) return 0;
    if (llama_model_n_layer(weights) != 16 || llama_model_n_head_kv(weights) != 8 ||
        llama_model_n_ctx_train(weights) < capacity) return -4;
    auto cp = llama_context_default_params();
    cp.n_ctx = capacity;
    cp.n_batch = cp.n_ubatch = 512;
    cp.n_seq_max = 1;
    cp.n_threads = cp.n_threads_batch = 4;
    cp.flash_attn_type = LLAMA_FLASH_ATTN_TYPE_ENABLED;
    cp.offload_kqv = true;
    switch (bits) {
        case 16: cp.type_k = cp.type_v = GGML_TYPE_F16; break;
        case 8: cp.type_k = cp.type_v = GGML_TYPE_Q8_0; break;
        case 4: cp.type_k = cp.type_v = GGML_TYPE_Q4_0; break;
        default: return -5;
    }
    ctx = llama_init_from_model(weights, cp);
    if (!ctx || llama_n_ctx(ctx) != unsigned(capacity)) return -6;
    batch = llama_batch_ext_init(ctx);
    return batch ? 0 : -7;
}

void atlas_close() {
    if (batch) llama_batch_ext_free(batch);
    if (ctx) llama_free(ctx);
    if (weights) llama_model_free(weights);
    batch = nullptr;
    ctx = nullptr;
    weights = nullptr;
    vocab = nullptr;
    pos = 0;
    llama_backend_free();
}

int atlas_encode(const char * text, int len, int32_t * dst, int max_tokens) {
    return llama_tokenize(vocab, text, len, dst, max_tokens, false, true);
}

int atlas_text(const int32_t * ids, int n, char * dst, int capacity) {
    return llama_detokenize(vocab, ids, n, dst, capacity, false, true);
}

int atlas_stop(int token) { return llama_vocab_is_eog(vocab, token); }

int atlas_trim(int length) {
    auto mem = llama_get_memory(ctx);
    if (length > pos || length < 0 || !llama_memory_seq_rm(mem, 0, length, -1)) return -1;
    if (llama_memory_seq_pos_max(mem, 0) != length - 1) return -2;
    pos = length;
    return 0;
}

int atlas_step(const int32_t * ids, int n, float * save) {
    if (n < 1 || n > 512) return -1;
    llama_batch_ext_clear(batch);
    for (int i = 0; i < n; ++i) {
        int idx = llama_batch_ext_add_token(batch, 0, ids[i]);
        llama_pos p = pos + i;
        if (idx < 0 || !llama_batch_ext_set_pos(batch, idx, &p) ||
            !llama_batch_ext_set_output_logits(batch, idx, i == n-1)) return -2;
    }
    int result = llama_process(ctx, LLAMA_PROCESS_TYPE_DECODE, batch);
    if (result != 0) return -10 - result;
    llama_synchronize(ctx);
    pos += n;
    auto logits = llama_get_logits_ith(ctx, -1);
    if (!logits) return -3;
    const int count = llama_vocab_n_tokens(vocab);
    if (save) std::memcpy(save, logits, count * sizeof(float));
    auto best = std::max_element(logits, logits + count);
    return std::isfinite(*best) ? int(best - logits) : -4;
}
}
