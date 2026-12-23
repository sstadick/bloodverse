// Optional control for the "blocks" stage on a standard 18-byte BGZF header.
// The Blood decoder and Perbase do not link this benchmark.
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <libdeflate.h>

static unsigned char src[65536], dst[65536];
static char buffer[65536];

static uint32_t little(const unsigned char *p) {
    return p[0] | (p[1] << 8) | (p[2] << 16) | ((uint32_t)p[3] << 24);
}

static int count(FILE *stream, struct libdeflate_decompressor *decoder, uint64_t *sum) {
    size_t n;
    while ((n = fread(src, 1, 18, stream))) {
        if (n != 18 || memcmp(src, "\x1f\x8b\x08\x04", 4) ||
            memcmp(src + 10, "\x06\x00\x42\x43\x02\x00", 6)) return 4;
        const size_t size = 1 + (size_t)src[16] + (src[17] << 8);
        if (size < 28 || size > sizeof src || fread(src + 18, 1, size - 18, stream) != size - 18)
            return 5;
        size_t used, written;
        if (libdeflate_deflate_decompress_ex(decoder, src + 18, size - 26, dst, sizeof dst,
                                              &used, &written) != LIBDEFLATE_SUCCESS ||
            used != size - 26 || written != little(src + size - 4) ||
            libdeflate_crc32(0, dst, written) != little(src + size - 8)) return 6;
        *sum += written;
    }
    return ferror(stream) ? 7 : 0;
}

int main(int argc, char **argv) {
    if (argc == 2 && !strcmp(argv[1], "--version")) {
        puts(LIBDEFLATE_VERSION_STRING);
        return 0;
    }
    if (argc != 3 || strcmp(argv[1], "blocks")) {
        fputs("Usage: libdeflate-blocks blocks DATA.bam\n", stderr);
        return 1;
    }
    FILE *stream = fopen(argv[2], "rb");
    if (!stream) {
        perror(argv[2]);
        return 2;
    }
    setvbuf(stream, buffer, _IOFBF, sizeof buffer);
    struct libdeflate_decompressor *decoder = libdeflate_alloc_decompressor();
    uint64_t total = 0;
    int status = decoder ? count(stream, decoder, &total) : 3;
    if (decoder) libdeflate_free_decompressor(decoder);
    if (fclose(stream) && !status) return 7;
    if (status) {
        fprintf(stderr, "libdeflate block check failed (%d)\n", status);
        return status;
    }
    printf("%" PRIu64 "\n", total);
    return 0;
}
