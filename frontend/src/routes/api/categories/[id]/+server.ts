import { json } from '@sveltejs/kit';
import { db } from '$lib/server/db';
import { requireAdmin } from '$lib/server/auth';

export async function PATCH(event) {
  requireAdmin(event);
  const name = String((await event.request.json()).name ?? '').trim();
  if (!name) return json({ error: 'Category name is required' }, { status: 400 });
  try { return json(await db.category.update({ where: { id: event.params.id }, data: { name } })); }
  catch { return json({ error: 'Unable to rename category; check that the name is unique.' }, { status: 409 }); }
}
export async function DELETE(event) {
  requireAdmin(event);
  try { await db.category.delete({ where: { id: event.params.id } }); return json({ ok: true }); }
  catch { return json({ error: 'Unable to delete category.' }, { status: 400 }); }
}
