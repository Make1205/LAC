#include <stdio.h>
#include <string.h>

#include "api.h"

int main(void) {
    unsigned char pk[CRYPTO_PUBLICKEYBYTES];
    unsigned char sk[CRYPTO_SECRETKEYBYTES];
    unsigned char ct[CRYPTO_CIPHERTEXTBYTES];
    unsigned char ss_enc[CRYPTO_BYTES];
    unsigned char ss_dec[CRYPTO_BYTES];

    if (crypto_kem_keypair(pk, sk) != 0) {
        fprintf(stderr, "crypto_kem_keypair failed\n");
        return 1;
    }
    if (crypto_kem_enc(ct, ss_enc, pk) != 0) {
        fprintf(stderr, "crypto_kem_enc failed\n");
        return 1;
    }
    if (crypto_kem_dec(ss_dec, ct, sk) != 0) {
        fprintf(stderr, "crypto_kem_dec failed\n");
        return 1;
    }
    if (memcmp(ss_enc, ss_dec, CRYPTO_BYTES) != 0) {
        fprintf(stderr, "shared-secret mismatch\n");
        return 1;
    }

    printf("LOCAL_CORRECTNESS=pass\n");
    printf("STRENGTH=%s\n", CRYPTO_ALGNAME);
    printf("Q=%d\n", Q);
    printf("CRYPTO_PUBLICKEYBYTES=%d\n", CRYPTO_PUBLICKEYBYTES);
    printf("CRYPTO_CIPHERTEXTBYTES=%d\n", CRYPTO_CIPHERTEXTBYTES);
    printf("CRYPTO_SECRETKEYBYTES=%d\n", CRYPTO_SECRETKEYBYTES);
    printf("CRYPTO_BYTES=%d\n", CRYPTO_BYTES);
    return 0;
}
