import { json } from '@sveltejs/kit';
import { db } from '$lib/server/db';
import { requireAdmin } from '$lib/server/auth';

export async function GET(event) {
  requireAdmin(event);
  const [sales, purchases, products, customers] = await Promise.all([
    db.sale.aggregate({ _sum: { total: true }, _count: { id: true } }),
    db.purchase.aggregate({ _sum: { total: true }, _count: { id: true } }),
    db.product.count(),
    db.customer.count()
  ]);
  return json({ sales: sales._sum.total ?? 0, saleCount: sales._count.id, purchases: purchases._sum.total ?? 0, purchaseCount: purchases._count.id, products, customers });
}
