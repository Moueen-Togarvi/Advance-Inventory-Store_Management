<script lang="ts">
  let email = $state('');
  let password = $state('');
  let loading = $state(false);
  let error = $state('');

  async function submit() {
    loading = true;
    error = '';
    if (!email || !password) error = 'Enter your email and password.';
    else {
      const response = await fetch('/api/auth/login', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ email, password }) });
      if (response.ok) window.location.href = '/';
      else error = (await response.json().catch(() => ({}))).error ?? 'Unable to sign in.';
    }
    loading = false;
  }

  function fillDemo(role: 'admin' | 'staff') {
    if (role === 'admin') { email = 'admin@stockpilot.local'; password = 'Admin123!'; }
    else { email = 'staff@stockpilot.local'; password = 'Staff123!'; }
  }
</script>

<svelte:head><title>Sign in | StockPilot</title></svelte:head>

<main class="flex min-h-screen items-center justify-center bg-slate-50 px-4 py-10">
  <section class="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-7 shadow-sm sm:p-9">
    <div class="mb-8 flex items-center gap-3"><div class="grid h-11 w-11 place-items-center rounded-xl bg-emerald-600 text-lg font-bold text-white">S</div><div><p class="font-display font-semibold text-slate-900">StockPilot</p><p class="text-xs text-slate-500">Store management</p></div></div>
    <h1 class="font-display text-2xl font-semibold text-slate-950">Welcome back</h1>
    <p class="mt-2 text-sm text-slate-500">Sign in to manage your inventory and sales.</p>
    <div class="mt-6 grid grid-cols-2 gap-2"><button type="button" onclick={() => fillDemo('admin')} class="min-h-10 rounded-lg border border-emerald-200 bg-emerald-50 text-xs font-semibold text-emerald-700 hover:bg-emerald-100">Fill Admin demo</button><button type="button" onclick={() => fillDemo('staff')} class="min-h-10 rounded-lg border border-slate-200 bg-slate-50 text-xs font-semibold text-slate-700 hover:bg-slate-100">Fill Staff demo</button></div>
    <form class="mt-5 space-y-5" onsubmit={(event) => { event.preventDefault(); submit(); }}>
      <label class="block"><span class="mb-2 block text-sm font-medium text-slate-700">Email address</span><input bind:value={email} type="email" autocomplete="email" placeholder="admin@store.com" class="h-11 w-full rounded-lg border border-slate-200 px-3 text-sm outline-none transition focus:border-emerald-500 focus:ring-2 focus:ring-emerald-100" /></label>
      <label class="block"><span class="mb-2 block text-sm font-medium text-slate-700">Password</span><input bind:value={password} type="password" autocomplete="current-password" placeholder="Enter your password" class="h-11 w-full rounded-lg border border-slate-200 px-3 text-sm outline-none transition focus:border-emerald-500 focus:ring-2 focus:ring-emerald-100" /></label>
      <div class="flex justify-end"><a href="/login" class="text-sm font-semibold text-emerald-600 hover:text-emerald-700">Forgot password?</a></div>
      {#if error}<p role="alert" class="rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700">{error}</p>{/if}
      <button disabled={loading} class="h-11 w-full rounded-lg bg-emerald-600 text-sm font-semibold text-white transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-60">{loading ? 'Signing in…' : 'Sign in'}</button>
    </form>
    <p class="mt-7 text-center text-xs text-slate-400">Admin and Staff access only</p>
  </section>
</main>
