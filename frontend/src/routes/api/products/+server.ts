import { json } from '@sveltejs/kit';
import { db } from '$lib/server/db';
import { requireAdmin } from '$lib/server/auth';

export async function GET() {
  const products = await db.product.findMany({ include: { category: true }, orderBy: { createdAt: 'desc' } });
  return json(products);
}

export async function POST(event) {
  requireAdmin(event);
  const request = event.request;
  const body = await request.json();
  if (!body.name || body.costPrice == null || body.sellingPrice == null) {
    return json({ error: 'name, costPrice, and sellingPrice are required' }, { status: 400 });
  }
  const quantity = Number(body.quantity ?? 0); const costPrice = Number(body.costPrice); const sellingPrice = Number(body.sellingPrice);
  if (!Number.isInteger(quantity) || quantity < 0 || !Number.isFinite(costPrice) || costPrice < 0 || !Number.isFinite(sellingPrice) || sellingPrice < 0) return json({ error: 'Prices and quantity must be valid non-negative numbers' }, { status: 400 });
  try {
    const product = await db.product.create({ data: {
      name: String(body.name).trim(), sku: body.sku ? String(body.sku).trim() : null, barcode: body.barcode ? String(body.barcode).trim() : null,
      quantity, costPrice, sellingPrice, categoryId: body.categoryId || null
    }, include: { category: true } });
    return json(product, { status: 201 });
  } catch (error) { return json({ error: error instanceof Error && 'code' in error && error.code === 'P2002' ? 'SKU or barcode is already in use' : 'Unable to create product' }, { status: 400 }); }
}
