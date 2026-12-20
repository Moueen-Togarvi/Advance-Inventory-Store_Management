import { json } from '@sveltejs/kit';
import { db } from '$lib/server/db';

export async function POST({ request }) {
  const body = await request.json();
  if (!body.supplierId || !Array.isArray(body.items) || !body.items.length) return json({ error: 'supplierId and items are required' }, { status: 400 });
  try {
    const total = body.items.reduce((sum: number, item: { quantity: number; unitCost: number; discount?: number }) => sum + Number(item.quantity) * Number(item.unitCost) - Number(item.discount ?? 0), 0);
    const purchaseCreate = db.purchase.create({ data: {
      supplierId: body.supplierId, invoiceNumber: body.invoiceNumber ?? `PUR-${Date.now()}`, total,
      items: { create: body.items.map((item: { productId: string; quantity: number; unitCost: number; discount?: number }) => ({ productId: item.productId, quantity: Number(item.quantity), unitCost: Number(item.unitCost), discount: Number(item.discount ?? 0) })) },
      payments: { create: (body.payments ?? []).map((payment: { amount: number; method: string }) => ({ amount: Number(payment.amount), method: payment.method })) }
    }, include: { items: true, payments: true } });
    const stockUpdates = body.items.map((item: { productId: string; quantity: number }) => db.product.update({ where: { id: item.productId }, data: { quantity: { increment: Number(item.quantity) } } }));
    const [purchase] = await db.$transaction([purchaseCreate, ...stockUpdates]);
    /*
      const total = body.items.reduce((sum: number, item: { quantity: number; unitCost: number; discount?: number }) => sum + Number(item.quantity) * Number(item.unitCost) - Number(item.discount ?? 0), 0);
      const created = await tx.purchase.create({ data: { supplierId: body.supplierId, invoiceNumber: body.invoiceNumber ?? `PUR-${Date.now()}`, total, items: { create: body.items.map((item: { productId: string; quantity: number; unitCost: number; discount?: number }) => ({ productId: item.productId, quantity: Number(item.quantity), unitCost: Number(item.unitCost), discount: Number(item.discount ?? 0) })) }, payments: { create: (body.payments ?? []).map((payment: { amount: number; method: string }) => ({ amount: Number(payment.amount), method: payment.method })) } }, include: { items: true, payments: true } });
      for (const item of body.items) await tx.product.update({ where: { id: item.productId }, data: { quantity: { increment: Number(item.quantity) } } });
      return created;
    }); */
    return json(purchase, { status: 201 });
  } catch (error) { return json({ error: error instanceof Error ? error.message : 'Unable to create purchase' }, { status: 400 }); }
}
