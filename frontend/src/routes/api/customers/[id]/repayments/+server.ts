import { json } from '@sveltejs/kit';
import { db } from '$lib/server/db';

export async function POST({ params, request }) {
  const body = await request.json();
  const amount = Number(body.amount);
  if (!amount || amount <= 0 || !body.method) return json({ error: 'amount and method are required' }, { status: 400 });
  try {
    const payment = await db.$transaction(async (tx) => {
      const customer = await tx.customer.findUnique({ where: { id: params.id } });
      if (!customer) throw new Error('Customer not found');
      const created = await tx.customerPayment.create({ data: { customerId: customer.id, amount, method: body.method, notes: body.notes } });
      await tx.customerLedgerEntry.create({ data: { customerId: customer.id, type: 'PAYMENT', amount, referenceId: created.id, note: body.notes } });
      return created;
    });
    return json(payment, { status: 201 });
  } catch (error) { return json({ error: error instanceof Error ? error.message : 'Unable to record repayment' }, { status: 400 }); }
}
