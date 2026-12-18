// Numbers for textures of half floats.

/** Half floats, rounded to the nearest as the GPU rounds floats sent for a texture of half floats. */
export function halfFloats(values: Float32Array): Uint16Array<ArrayBuffer> {
  const bits = new Uint32Array(values.buffer, values.byteOffset, values.length);
  const out = new Uint16Array(values.length);
  for (let i = 0; i < bits.length; i++) {
    const x = bits[i]!;
    const sign = (x >>> 16) & 0x8000;
    const exponent = ((x >>> 23) & 0xff) - 112;
    const mantissa = x & 0x7fffff;
    if (exponent >= 31) {
      // Too large, or not a number.
      out[i] = sign | 0x7c00 | (exponent === 143 && mantissa ? 0x200 : 0);
    } else if (exponent > 0) {
      const half = (exponent << 10) | (mantissa >> 13);
      const rest = mantissa & 0x1fff;
      // A carry into the exponent is right: it rounds up to the next power of two.
      out[i] = sign | (half + (rest > 0x1000 || (rest === 0x1000 && half & 1) ? 1 : 0));
    } else if (exponent > -11) {
      // Below the smallest normal half float.
      const whole = mantissa | 0x800000;
      const shift = 14 - exponent;
      const half = whole >> shift;
      const rest = whole & ((1 << shift) - 1);
      const middle = 1 << (shift - 1);
      out[i] = sign | (half + (rest > middle || (rest === middle && half & 1) ? 1 : 0));
    } else {
      out[i] = sign;
    }
  }
  return out;
}
