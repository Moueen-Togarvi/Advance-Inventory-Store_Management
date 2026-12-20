import { json } from '@sveltejs/kit';
import { db } from '$lib/server/db';
import { requireAdmin } from '$lib/server/auth';

export async function PATCH(event) {
  requireAdmin(event);
  const body = await event.request.json();
  const data: Record<string, unknown> = {};
  for (const key of ['name', 'sku', 'barcode'] as const) if (body[key] !== undefined) data[key] = key !== 'name' && !body[key] ? null : String(body[key]).trim();
  if (body.quantity !== undefined) { const quantity = Number(body.quantity); if (!Number.isInteger(quantity) || quantity < 0) return json({ error: 'Quantity must be a non-negative whole number' }, { status: 400 }); data.quantity = quantity; }
  for (const key of ['costPrice', 'sellingPrice'] as const) if (body[key] !== undefined) { const value = Number(body[key]); if (!Number.isFinite(value) || value < 0) return json({ error: 'Prices must be non-negative numbers' }, { status: 400 }); data[key] = value; }
  if (body.categoryId !== undefined) data.categoryId = body.categoryId || null;
  try { return json(await db.product.update({ where: { id: event.params.id }, data, include: { category: true } })); }
  catch (error) { return json({ error: error instanceof Error && 'code' in error && error.code === 'P2002' ? 'SKU or barcode is already in use' : 'Unable to update product' }, { status: 400 }); }
}

export async function DELETE(event) {
  requireAdmin(event);
  try { await db.product.delete({ where: { id: event.params.id } }); return json({ ok: true }); }
  catch { return json({ error: 'This product is part of purchase or sales history and cannot be deleted. Set its stock to zero instead.' }, { status: 409 }); }
}
