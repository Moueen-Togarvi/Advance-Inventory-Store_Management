import { json } from '@sveltejs/kit';
import { clearSession } from '$lib/server/session';
export async function POST({ cookies }) { clearSession(cookies); return json({ ok: true }); }
