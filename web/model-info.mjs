export const SIZE = 241216270;
export const DIGEST = '21dc965f689a78d1604717bf561e40d5a236087c85a95584567835750549e822';

export async function validModel(bytes) {
  if (bytes.byteLength !== SIZE) return false;
  const hash = await crypto.subtle.digest('SHA-256', bytes);
  return Array.from(new Uint8Array(hash), b => b.toString(16).padStart(2, '0')).join('') === DIGEST;
}
