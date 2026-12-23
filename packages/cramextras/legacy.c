// Load the two optional CRAM codecs only on first use. Keep each library
// open for process lifetime so concurrent callers never invalidate a symbol.
#include <limits.h>
#include <stddef.h>
#include <stdint.h>

#if defined(__unix__) || defined(__APPLE__)
#include <dlfcn.h>
#include <pthread.h>

static pthread_once_t once_bz = PTHREAD_ONCE_INIT, once_xz = PTHREAD_ONCE_INIT;
static int (*unbz)(char *, unsigned *, char *, unsigned, int, int);
static int (*unxz)(uint64_t *, uint32_t, const void *, const uint8_t *,
                   size_t *, size_t, uint8_t *, size_t *, size_t);

static void load_bz(void) {
#ifdef __APPLE__
    void *lib = dlopen("/usr/lib/libbz2.1.0.dylib", RTLD_LOCAL | RTLD_NOW);
#else
    void *lib = dlopen("libbz2.so.1.0", RTLD_LOCAL | RTLD_NOW);
    if (!lib) lib = dlopen("libbz2.so.1", RTLD_LOCAL | RTLD_NOW);
#endif
    if (lib) unbz = dlsym(lib, "BZ2_bzBuffToBuffDecompress");
}

static void load_xz(void) {
#ifdef __APPLE__
    void *lib = dlopen("/usr/lib/liblzma.5.dylib", RTLD_LOCAL | RTLD_NOW);
#else
    void *lib = dlopen("liblzma.so.5", RTLD_LOCAL | RTLD_NOW);
#endif
    if (lib) unxz = dlsym(lib, "lzma_stream_buffer_decode");
}
#endif

// 0 success, 1 malformed stream, 2 implementation limit, -1 unavailable.
int32_t bloodverse_decode_legacy(uint8_t method, const uint8_t *src, size_t n,
                                uint8_t *dst, size_t size) {
#if defined(__unix__) || defined(__APPLE__)
    // The native APIs need a non-null pointer even for zero output bytes.
    uint8_t empty;
    if (size == 0) dst = &empty;
    if (method == 2) {
        if (n > UINT_MAX || size > UINT_MAX) return 2;
        pthread_once(&once_bz, load_bz);
        if (!unbz) return -1;
        unsigned written = size ? (unsigned)size : 1;
        int ret = unbz((char *)dst, &written, (char *)src, (unsigned)n, 0, 0);
        return ret != 0 || written != size;
    }
    if (method == 3) {
        pthread_once(&once_xz, load_xz);
        if (!unxz) return -1;
        size_t read = 0, written = 0;
        uint64_t memory = UINT64_C(256) << 20;
        int ret = unxz(&memory, 0, NULL, src, &read, n, dst, &written, size ? size : 1);
        if (ret == 6) return 2; // LZMA_MEMLIMIT_ERROR
        return ret != 0 || written != size || read != n;
    }
#endif
    return -1;
}
