// Hands a File from the Home page to /analyze across a client-side navigation.
// A File cannot go in a URL; module state survives soft navigation.
let pending: File | null = null;

export function setPendingFile(f: File) {
  pending = f;
}

export function takePendingFile(): File | null {
  const f = pending;
  pending = null;
  return f;
}
