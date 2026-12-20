import type { Handle } from '@sveltejs/kit';
import { readSession } from '$lib/server/session';

export const handle: Handle = async ({ event, resolve }) => {
  event.locals.user = readSession(event.cookies);
  const path = event.url.pathname;
  const publicPath = path === '/login' || path.startsWith('/api/auth') || path.startsWith('/_app') || path === '/favicon.png';
  if (!event.locals.user && !publicPath) {
    return new Response(null, { status: 303, headers: { location: '/login' } });
  }
  return resolve(event);
};
