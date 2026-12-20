import { json } from '@sveltejs/kit';
import { db } from '$lib/server/db';
import { requireAdmin, requireUser } from '$lib/server/auth';
import { hashPassword } from '$lib/server/session';

export async function GET(event) {
  requireUser(event);
  return json(await db.user.findMany({ select: { id: true, name: true, email: true, role: true, createdAt: true, _count: { select: { sales: true } } }, orderBy: { createdAt: 'asc' } }));
}
export async function POST(event) {
  requireAdmin(event);
  const body = await event.request.json();
  const name = String(body.name ?? '').trim(); const email = String(body.email ?? '').trim().toLowerCase(); const password = String(body.password ?? '');
  if (!name || !email || password.length < 8) return json({ error: 'Enter a name, email, and password with at least 8 characters.' }, { status: 400 });
  try { return json(await db.user.create({ data: { name, email, passwordHash: hashPassword(password), role: body.role === 'ADMIN' ? 'ADMIN' : 'STAFF' }, select: { id: true, name: true, email: true, role: true, createdAt: true } }), { status: 201 }); }
  catch { return json({ error: 'That email is already in use.' }, { status: 409 }); }
}
