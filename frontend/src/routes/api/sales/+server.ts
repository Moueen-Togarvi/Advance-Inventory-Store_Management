import { json } from '@sveltejs/kit';
import { db } from '$lib/server/db';
import { requireUser } from '$lib/server/auth';

export async function GET(event) {
  requireUser(event);
  const from = event.url.searchParams.get('from');
  const to = event.url.searchParams.get('to');
  const cashierId = event.url.searchParams.get('cashierId');
  const where = {
    ...(from || to ? { createdAt: { ...(from ? { gte: new Date(`${from}T00:00:00`) } : {}), ...(to ? { lte: new Date(`${to}T23:59:59.999`) } : {}) } } : {}),
    ...(cashierId ? { cashierId } : {})
  };
  const sales = await db.sale.findMany({ where, include: { cashier: { select: { id: true, name: true, email: true } }, customer: { select: { name: true } }, payments: true, items: { include: { product: { select: { name: true } } } } }, orderBy: { createdAt: 'desc' } });
  return json(sales);
}

export async function POST({ request }) {
  const body = await request.json();
  const items = Array.isArray(body.items) ? body.items : [];
  if (!items.length || !body.cashierId || !Array.isArray(body.payments)) return json({ error: 'cashierId, items, and payments are required' }, { status: 400 });
  try {
    const products = await Promise.all(items.map((item: { productId: string }) => db.product.findUnique({ where: { id: item.productId } })));
    for (const [index, product] of products.entries()) {
      const requested = Number(items[index].quantity);
      if (!product || !Number.isInteger(requested) || requested < 1) throw new Error('Invalid product or quantity');
      if (product.quantity < requested) throw new Error(`Insufficient stock for ${product.name}`);
    }
    const total = items.reduce((sum: number, item: { quantity: number; unitPrice: number }) => sum + Number(item.quantity) * Number(item.unitPrice), 0);
    const [created] = await db.$transaction([
      db.sale.create({ data: { invoiceNumber: `INV-${Date.now()}`, cashierId: String(body.cashierId), customerId: body.customerId ?? null, fulfillmentType: ['DINE_IN', 'PICK_UP', 'DELIVERY'].includes(body.fulfillmentType) ? body.fulfillmentType : 'DINE_IN', total,
        items: { create: items.map((item: { productId: string; quantity: number; unitPrice: number }) => ({ productId: item.productId, quantity: Number(item.quantity), unitPrice: Number(item.unitPrice) })) },
        payments: { create: body.payments.map((payment: { amount: number; method: string }) => ({ amount: Number(payment.amount), method: payment.method })) } }, include: { items: true, payments: true } }),
      ...items.map((item: { productId: string; quantity: number }) => db.product.update({ where: { id: item.productId }, data: { quantity: { decrement: Number(item.quantity) } } }))
    ]);
    return json(await db.sale.findUnique({ where: { id: created.id }, include: { items: true, payments: true } }), { status: 201 });
  } catch (error) {
    return json({ error: error instanceof Error ? error.message : 'Unable to create sale' }, { status: 400 });
  }
}
