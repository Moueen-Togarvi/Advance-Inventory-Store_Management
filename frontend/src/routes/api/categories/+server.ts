import { json } from '@sveltejs/kit';
import { db } from '$lib/server/db';
import { requireAdmin, requireUser } from '$lib/server/auth';

export async function GET(event) { requireUser(event); return json(await db.category.findMany({ include: { _count: { select: { products: true } } }, orderBy: { name: 'asc' } })); }
export async function POST(event) {
  requireAdmin(event);
  const name = String((await event.request.json()).name ?? '').trim();
  if (!name) return json({ error: 'Category name is required' }, { status: 400 });
  try { return json(await db.category.create({ data: { name }, include: { _count: { select: { products: true } } } }), { status: 201 }); }
  catch { return json({ error: 'That category already exists' }, { status: 409 }); }
}
