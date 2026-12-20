import { redirect } from '@sveltejs/kit';
import type { RequestEvent } from '@sveltejs/kit';

export type AuthUser = { id: string; name: string; email: string; role: 'ADMIN' | 'STAFF' };

export function requireUser(event: RequestEvent): AuthUser {
  const user = event.locals.user as AuthUser | undefined;
  if (!user) redirect(303, '/login');
  return user;
}

export function requireAdmin(event: RequestEvent): AuthUser {
  const user = requireUser(event);
  if (user.role !== 'ADMIN') throw new Response('Admin access required', { status: 403 });
  return user;
}
