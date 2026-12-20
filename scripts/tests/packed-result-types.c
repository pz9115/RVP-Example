/* Distinguish the packed and scalar results even when both are 64 bits.  */
#include <riscv_packed_simd.h>

#define CHECK(name, result, ...) \
  _Static_assert (_Generic (&__riscv_##name, result (*) (__VA_ARGS__): 1, \
                            default: 0), "wrong type for __riscv_" #name)

CHECK (pm2add_i32x2, int32x2_t, int16x4_t, int16x4_t);
CHECK (pm2sub_x_i32x2, int32x2_t, int16x4_t, int16x4_t);
CHECK (pm2add_i64, int64_t, int32x2_t, int32x2_t);
CHECK (pm2sub_x_i64, int64_t, int32x2_t, int32x2_t);
CHECK (pm4adda_i64, int64_t, int64_t, int16x4_t, int16x4_t);
CHECK (pabs_u8x4, uint8x4_t, int8x4_t);
CHECK (pabd_u16x2, uint16x2_t, int16x2_t, int16x2_t);
