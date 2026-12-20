import { createHmac, timingSafeEqual } from 'node:crypto';
import type { Cookies } from '@sveltejs/kit';

const COOKIE = 'stockpilot_session';
const secret = () => process.env.AUTH_SECRET ?? 'development-only-change-me';

export function hashPassword(password: string) { return createHmac('sha256', secret()).update(password).digest('hex'); }
export function verifyPassword(password: string, hash: string) { return hash === hashPassword(password); }

export function setSession(cookies: Cookies, user: { id: string; name: string; email: string; role: 'ADMIN' | 'STAFF' }) {
  const payload = Buffer.from(JSON.stringify(user)).toString('base64url');
  const signature = createHmac('sha256', secret()).update(payload).digest('base64url');
  cookies.set(COOKIE, `${payload}.${signature}`, { path: '/', httpOnly: true, sameSite: 'lax', secure: process.env.NODE_ENV === 'production', maxAge: 60 * 60 * 12 });
}

export function readSession(cookies: Cookies) {
  const value = cookies.get(COOKIE);
  if (!value) return undefined;
  const [payload, signature] = value.split('.');
  if (!payload || !signature) return undefined;
  const expected = createHmac('sha256', secret()).update(payload).digest('base64url');
  if (signature.length !== expected.length || !timingSafeEqual(Buffer.from(signature), Buffer.from(expected))) return undefined;
  try { return JSON.parse(Buffer.from(payload, 'base64url').toString()) as { id: string; name: string; email: string; role: 'ADMIN' | 'STAFF' }; } catch { return undefined; }
}

export function clearSession(cookies: Cookies) { cookies.delete(COOKIE, { path: '/' }); }
