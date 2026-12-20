import { json } from '@sveltejs/kit';
import { db } from '$lib/server/db';
import { setSession, verifyPassword } from '$lib/server/session';

export async function POST({ request, cookies }) {
  const { email, password } = await request.json();
  if (!email || !password) return json({ error: 'Email and password are required' }, { status: 400 });
  const user = await db.user.findUnique({ where: { email: String(email).toLowerCase() } });
  if (!user || !verifyPassword(String(password), user.passwordHash)) return json({ error: 'Invalid email or password' }, { status: 401 });
  setSession(cookies, { id: user.id, name: user.name, email: user.email, role: user.role });
  return json({ user: { id: user.id, name: user.name, email: user.email, role: user.role } });
}
