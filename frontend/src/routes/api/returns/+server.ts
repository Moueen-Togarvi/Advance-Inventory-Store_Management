import { json } from '@sveltejs/kit';
import { db } from '$lib/server/db';

export async function POST({ request }) {
  const body = await request.json();
  if (!body.saleId || !Array.isArray(body.items) || !body.items.length || !body.refundMethod) return json({ error: 'saleId, items, and refundMethod are required' }, { status: 400 });
  try {
    const result = await db.$transaction(async (tx) => {
      const sale = await tx.sale.findUnique({ where: { id: String(body.saleId) }, include: { items: true } });
      if (!sale) throw new Error('Sale not found');
      const amount = body.items.reduce((sum: number, item: { quantity: number; amount: number }) => sum + Number(item.amount) * Number(item.quantity), 0);
      const returned = await tx.saleReturn.create({ data: { saleId: sale.id, refundAmount: amount, refundMethod: body.refundMethod, reason: body.reason, items: { create: body.items.map((item: { productId: string; quantity: number; amount: number }) => ({ productId: item.productId, quantity: Number(item.quantity), amount: Number(item.amount) })) } }, include: { items: true } });
      for (const item of body.items) await tx.product.update({ where: { id: item.productId }, data: { quantity: { increment: Number(item.quantity) } } });
      return returned;
    });
    return json(result, { status: 201 });
  } catch (error) { return json({ error: error instanceof Error ? error.message : 'Unable to process return' }, { status: 400 }); }
}
