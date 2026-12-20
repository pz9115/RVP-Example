/* A pointer to writable storage would also compile with the old API.  */
#include <riscv_packed_simd.h>

int32x2_t
load_words (const int32_t *src)
{
  return __riscv_pld_i32x2 (src);
}
