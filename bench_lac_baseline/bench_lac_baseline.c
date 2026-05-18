#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <x86intrin.h>

#include "api.h"

#ifndef BENCH_ITERATIONS
#define BENCH_ITERATIONS 1000
#endif

static inline uint64_t bench_cycles(void) {
    unsigned int aux;
    return __rdtscp(&aux);
}

static int cmp_u64(const void *a, const void *b) {
    const uint64_t x = *(const uint64_t *)a;
    const uint64_t y = *(const uint64_t *)b;
    return (x > y) - (x < y);
}

static uint64_t median_u64(uint64_t *values, size_t n) {
    qsort(values, n, sizeof(values[0]), cmp_u64);
    if ((n & 1U) == 0) {
        return values[n / 2 - 1] / 2 + values[n / 2] / 2 +
               (values[n / 2 - 1] & values[n / 2] & 1U);
    }
    return values[n / 2];
}

int main(void) {
    const size_t iterations = BENCH_ITERATIONS;
    uint64_t *kg = calloc(iterations, sizeof(uint64_t));
    uint64_t *enc = calloc(iterations, sizeof(uint64_t));
    uint64_t *dec = calloc(iterations, sizeof(uint64_t));
    if (kg == NULL || enc == NULL || dec == NULL) {
        fprintf(stderr, "allocation failed\n");
        free(kg);
        free(enc);
        free(dec);
        return 2;
    }

    unsigned char pk[CRYPTO_PUBLICKEYBYTES];
    unsigned char sk[CRYPTO_SECRETKEYBYTES];
    unsigned char ct[CRYPTO_CIPHERTEXTBYTES];
    unsigned char ss_enc[CRYPTO_BYTES];
    unsigned char ss_dec[CRYPTO_BYTES];

    /* Check the public KEM API before collecting cycle counts. */
    if (crypto_kem_keypair(pk, sk) != 0) {
        fprintf(stderr, "crypto_kem_keypair failed\n");
        free(kg);
        free(enc);
        free(dec);
        return 1;
    }
    if (crypto_kem_enc(ct, ss_enc, pk) != 0) {
        fprintf(stderr, "crypto_kem_enc failed\n");
        free(kg);
        free(enc);
        free(dec);
        return 1;
    }
    if (crypto_kem_dec(ss_dec, ct, sk) != 0) {
        fprintf(stderr, "crypto_kem_dec failed\n");
        free(kg);
        free(enc);
        free(dec);
        return 1;
    }
    if (memcmp(ss_enc, ss_dec, CRYPTO_BYTES) != 0) {
        fprintf(stderr, "KEM shared-secret mismatch\n");
        free(kg);
        free(enc);
        free(dec);
        return 1;
    }

    /* Warm up the KEM path before collecting cycle counts. */
    for (size_t i = 0; i < 16; i++) {
        if (crypto_kem_keypair(pk, sk) != 0 ||
            crypto_kem_enc(ct, ss_enc, pk) != 0 ||
            crypto_kem_dec(ss_dec, ct, sk) != 0 ||
            memcmp(ss_enc, ss_dec, CRYPTO_BYTES) != 0) {
            fprintf(stderr, "KEM warm-up failed\n");
            free(kg);
            free(enc);
            free(dec);
            return 1;
        }
    }

    uint64_t t0, t1;
    for (size_t i = 0; i < iterations; i++) {
        t0 = bench_cycles();
        if (crypto_kem_keypair(pk, sk) != 0) {
            fprintf(stderr, "crypto_kem_keypair failed during benchmark\n");
            free(kg);
            free(enc);
            free(dec);
            return 1;
        }
        t1 = bench_cycles();
        kg[i] = t1 - t0;
    }

    if (crypto_kem_keypair(pk, sk) != 0) {
        fprintf(stderr, "crypto_kem_keypair failed before enc benchmark\n");
        free(kg);
        free(enc);
        free(dec);
        return 1;
    }
    for (size_t i = 0; i < iterations; i++) {
        t0 = bench_cycles();
        if (crypto_kem_enc(ct, ss_enc, pk) != 0) {
            fprintf(stderr, "crypto_kem_enc failed during benchmark\n");
            free(kg);
            free(enc);
            free(dec);
            return 1;
        }
        t1 = bench_cycles();
        enc[i] = t1 - t0;
    }

    if (crypto_kem_keypair(pk, sk) != 0 || crypto_kem_enc(ct, ss_enc, pk) != 0) {
        fprintf(stderr, "KEM setup failed before dec benchmark\n");
        free(kg);
        free(enc);
        free(dec);
        return 1;
    }
    for (size_t i = 0; i < iterations; i++) {
        t0 = bench_cycles();
        if (crypto_kem_dec(ss_dec, ct, sk) != 0) {
            fprintf(stderr, "crypto_kem_dec failed during benchmark\n");
            free(kg);
            free(enc);
            free(dec);
            return 1;
        }
        t1 = bench_cycles();
        dec[i] = t1 - t0;
    }

    if (memcmp(ss_enc, ss_dec, CRYPTO_BYTES) != 0) {
        fprintf(stderr, "KEM shared-secret mismatch\n");
        free(kg);
        free(enc);
        free(dec);
        return 1;
    }

    const uint64_t kg_med = median_u64(kg, iterations);
    const uint64_t enc_med = median_u64(enc, iterations);
    const uint64_t dec_med = median_u64(dec, iterations);

    printf("STRENGTH=%s\n", CRYPTO_ALGNAME);
    printf("Q=%d\n", Q);
    printf("CRYPTO_PUBLICKEYBYTES=%d\n", CRYPTO_PUBLICKEYBYTES);
    printf("CRYPTO_CIPHERTEXTBYTES=%d\n", CRYPTO_CIPHERTEXTBYTES);
    printf("CRYPTO_SECRETKEYBYTES=%d\n", CRYPTO_SECRETKEYBYTES);
    printf("CRYPTO_BYTES=%d\n", CRYPTO_BYTES);
    printf("ITERATIONS=%zu\n", iterations);
    printf("KG_CYCLES_MEDIAN=%llu\n", (unsigned long long)kg_med);
    printf("ENC_CYCLES_MEDIAN=%llu\n", (unsigned long long)enc_med);
    printf("DEC_CYCLES_MEDIAN=%llu\n", (unsigned long long)dec_med);
    printf("KG_KCYCLES_MEDIAN=%.3f\n", kg_med / 1000.0);
    printf("ENC_KCYCLES_MEDIAN=%.3f\n", enc_med / 1000.0);
    printf("DEC_KCYCLES_MEDIAN=%.3f\n", dec_med / 1000.0);

    free(kg);
    free(enc);
    free(dec);
    return 0;
}
