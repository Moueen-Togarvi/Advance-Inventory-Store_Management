import { json } from '@sveltejs/kit';

export async function POST({ request }) {
  const body = await request.json();
  const cloudName = process.env.PUBLIC_CLOUDINARY_CLOUD_NAME;
  const uploadPreset = process.env.PUBLIC_CLOUDINARY_UPLOAD_PRESET;
  if (!cloudName || !uploadPreset) return json({ error: 'Cloudinary environment variables are not configured' }, { status: 503 });
  if (!body.file) return json({ error: 'file is required as a base64 data URL' }, { status: 400 });
  const form = new FormData();
  form.append('file', body.file);
  form.append('upload_preset', uploadPreset);
  const response = await fetch(`https://api.cloudinary.com/v1_1/${cloudName}/image/upload`, { method: 'POST', body: form });
  const result = await response.json();
  if (!response.ok) return json({ error: result.error?.message ?? 'Cloudinary upload failed' }, { status: response.status });
  return json({ url: result.secure_url, publicId: result.public_id, width: result.width, height: result.height });
}
