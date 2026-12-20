<script lang="ts">
  import { onMount } from 'svelte';
  import { ArrowUpRight, Bell, ChevronDown, CircleDollarSign, CreditCard, LayoutDashboard, Menu, Package, Plus, ReceiptText, Search, ShoppingCart, Users, X } from 'lucide-svelte';
  import { lowStock, recentSales as sampleSales, stats } from '$lib/data';

  let mobileOpen = $state(false);
  let searchOpen = $state(false);
  let searchTerm = $state('');
  let notificationsOpen = $state(false);
  let profileOpen = $state(false);
  let signingOut = $state(false);
  let salesPage = $state(1);
  const salesPerPage = 8;
  type DashboardSale = { id: string; cashier: string; customer: string; amount: string; method: string; status: string };
  let recentSales = $state<DashboardSale[]>(sampleSales);
  let visibleSales = $derived(recentSales.slice((salesPage - 1) * salesPerPage, salesPage * salesPerPage));
  let salesPages = $derived(Math.max(1, Math.ceil(recentSales.length / salesPerPage)));
  async function loadRecentSales() {
    try {
      const response = await fetch('/api/sales');
      if (!response.ok) return;
      const records = await response.json();
      recentSales = records.map((sale: { invoiceNumber: string; cashier: { name: string }; customer: { name: string } | null; total: string | number; payments: { method: string; amount: string | number }[] }) => {
        const paid = sale.payments.reduce((sum, payment) => sum + Number(payment.amount), 0);
        const methodLabels: Record<string, string> = { CASH: 'Cash', BANK_CARD: 'Bank Card', JAZZCASH: 'JazzCash', EASYPAISA: 'Easypaisa', UDHAR: 'Udhaar' };
        return { id: `#${sale.invoiceNumber}`, cashier: sale.cashier.name, customer: sale.customer?.name ?? 'Walk-in customer', amount: `Rs. ${Number(sale.total).toLocaleString()}`, method: sale.payments.map((payment) => methodLabels[payment.method] ?? payment.method).join(', '), status: paid >= Number(sale.total) ? 'Paid' : 'Due' };
      });
      salesPage = 1;
    } catch { /* Keep the dashboard's fallback rows if the sales service is unavailable. */ }
  }
  const quickLinks = [
    { label: 'Dashboard', href: '/' }, { label: 'POS sales', href: '/pos' }, { label: 'Sales records', href: '/sales' }, { label: 'Staff management', href: '/staff' },
    { label: 'Products', href: '/products' }, { label: 'Purchases', href: '/purchases' },
    { label: 'Customers', href: '/customers' }, { label: 'Returns', href: '/returns' },
    { label: 'Reports', href: '/reports' }
  ];
  let searchResults = $derived(quickLinks.filter((item) => item.label.toLowerCase().includes(searchTerm.toLowerCase())));
  async function logout() {
    signingOut = true;
    await fetch('/api/auth/logout', { method: 'POST' });
    window.location.href = '/login';
  }
  const nav = [
    { label: 'Dashboard', icon: LayoutDashboard, active: true },
    { label: 'POS Sales', icon: ShoppingCart },
    { label: 'Products', icon: Package },
    { label: 'Purchases', icon: ReceiptText },
    { label: 'Customers', icon: Users },
    { label: 'Returns', icon: ReceiptText }
  ];
  onMount(loadRecentSales);
</script>

<svelte:head><title>Dashboard | Advance Inventory</title><meta name="description" content="Inventory and point of sale dashboard" /></svelte:head>

<div class="dashboard-root min-h-screen bg-white">
  {#if mobileOpen}<button aria-label="Close navigation" class="fixed inset-0 z-30 bg-slate-950/30 lg:hidden" onclick={() => (mobileOpen = false)}></button>{/if}
  <aside class="fixed inset-y-0 left-0 z-40 flex w-52 flex-col border-r border-[#e3ebe7] bg-[#f3f8f5] transition-transform lg:translate-x-0 {mobileOpen ? 'translate-x-0' : '-translate-x-full'}">
    <div class="flex h-14 items-center justify-between border-b border-[#e3ebe7] px-3">
      <div class="flex items-center gap-2"><div class="grid h-8 w-8 place-items-center rounded-full bg-emerald-600 text-white"><Package size={16} /></div><div><p class="text-sm font-semibold text-slate-900">StockPilot</p><p class="text-[10px] text-slate-500">Store management</p></div></div>
      <button class="rounded-lg p-2 text-slate-500 lg:hidden" aria-label="Close menu" onclick={() => (mobileOpen = false)}><X size={20} /></button>
    </div>
    <nav class="flex-1 space-y-0.5 overflow-y-auto p-2" aria-label="Main navigation">
      <p class="mb-1 px-2 text-[10px] font-medium uppercase tracking-wide text-slate-400">Core</p>
      {#each nav as item}
        <a href={item.label === 'Products' ? '/products' : item.label === 'POS Sales' ? '/pos' : item.label === 'Customers' ? '/customers' : item.label === 'Purchases' ? '/purchases' : item.label === 'Returns' ? '/returns' : '/'} class="flex min-h-8 items-center gap-2 rounded-md px-2.5 text-[12px] font-medium transition-colors {item.active ? 'bg-[#d9f2e1] text-emerald-700' : 'text-slate-600 hover:bg-white hover:text-slate-900'}"><item.icon size={16} strokeWidth={item.active ? 2.4 : 2} />{item.label}</a>
      {/each}
      <p class="mb-1 mt-5 px-2 text-[10px] font-medium uppercase tracking-wide text-slate-400">Manage</p>
      <a href="/reports" class="flex min-h-8 items-center gap-2 rounded-md px-2.5 text-[12px] font-medium text-slate-600 hover:bg-white"><CircleDollarSign size={16} />Reports</a>
      <a href="/purchases" class="flex min-h-8 items-center gap-2 rounded-md px-2.5 text-[12px] font-medium text-slate-600 hover:bg-white"><CreditCard size={16} />Expenses</a>
    </nav>
    <div class="m-2 rounded-xl border border-[#dbe8e0] bg-white p-3"><p class="text-xs font-medium text-slate-800">Need a quick sale?</p><p class="mt-1 text-[11px] leading-4 text-slate-500">Create an invoice fast.</p><a href="/pos" class="mt-3 flex h-8 w-full items-center justify-center gap-2 rounded-md bg-emerald-600 text-xs font-semibold text-white hover:bg-emerald-700"><Plus size={13} />New sale</a></div>
  </aside>

  <main class="lg:pl-52">
    <header class="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-[#e3ebe7] bg-white/95 px-4 backdrop-blur sm:px-6 lg:px-8">
      <div class="flex items-center gap-3"><button class="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden" aria-label="Open menu" onclick={() => (mobileOpen = true)}><Menu size={21} /></button><div><p class="text-xs font-medium text-slate-400">Monday, 20 December 2026</p><h1 class="font-display text-lg font-semibold text-slate-900 sm:text-xl">Good morning, Admin</h1></div></div>
      <div class="flex items-center gap-2 sm:gap-4">
        <div class="relative hidden md:block"><button onclick={() => { searchOpen = !searchOpen; notificationsOpen = false; profileOpen = false; }} class="flex h-10 items-center gap-2 rounded-lg border border-slate-200 px-3 text-sm text-slate-700 hover:bg-slate-50"><Search size={17} />Search anything</button>
          {#if searchOpen}<div class="absolute right-0 top-12 z-50 w-72 rounded-lg border border-slate-200 bg-white p-2 shadow-lg"><input bind:value={searchTerm} placeholder="Search pages…" class="h-9 w-full rounded-md border border-slate-200 px-3 text-sm" />{#each searchResults as item}<a href={item.href} class="block rounded-md px-3 py-2 text-sm text-slate-800 hover:bg-slate-50">{item.label}</a>{:else}<p class="px-3 py-2 text-xs text-slate-500">No matching pages</p>{/each}</div>{/if}
        </div>
        <div class="relative"><button aria-label="Notifications" onclick={() => { notificationsOpen = !notificationsOpen; searchOpen = false; profileOpen = false; }} class="relative rounded-lg p-2 text-slate-700 hover:bg-slate-100"><Bell size={19} /><span class="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-emerald-500"></span></button>
          {#if notificationsOpen}<div class="absolute right-0 top-11 z-50 w-72 rounded-lg border border-slate-200 bg-white p-3 shadow-lg"><div class="mb-2 flex items-center justify-between"><b class="text-sm text-slate-900">Notifications</b><span class="text-[10px] text-slate-500">{lowStock.length} alerts</span></div>{#each lowStock as item}<a href="/products" class="block border-t border-slate-100 py-2"><span class="block text-xs font-semibold text-slate-800">Low stock: {item.name}</span><span class="text-[11px] text-slate-500">{item.stock} left · minimum {item.minimum}</span></a>{/each}</div>{/if}
        </div>
        <div class="hidden h-9 w-px bg-slate-200 sm:block"></div>
        <div class="relative"><button onclick={() => { profileOpen = !profileOpen; searchOpen = false; notificationsOpen = false; }} class="flex items-center gap-2 rounded-lg p-1.5 hover:bg-slate-50"><div class="grid h-9 w-9 place-items-center rounded-full bg-emerald-100 text-sm font-semibold text-emerald-700">AR</div><span class="hidden text-left text-sm sm:block"><b class="block font-medium text-slate-800">Admin</b><small class="text-xs text-slate-500">Administrator</small></span><ChevronDown size={16} class="hidden text-slate-400 sm:block" /></button>
          {#if profileOpen}<div class="absolute right-0 top-12 z-50 w-44 rounded-lg border border-slate-200 bg-white p-1.5 shadow-lg"><div class="border-b border-slate-100 px-2 py-2"><p class="text-xs font-semibold text-slate-900">Admin</p><p class="text-[11px] text-slate-500">Administrator</p></div><button disabled={signingOut} onclick={logout} class="w-full rounded-md px-2 py-2 text-left text-sm text-slate-800 hover:bg-slate-50 disabled:opacity-50">{signingOut ? 'Signing out…' : 'Log out'}</button></div>{/if}
        </div>
      </div>
    </header>
    <div class="space-y-5 p-4 sm:p-6 lg:p-8">
      <section class="flex justify-end"><div class="flex gap-2"><a href="/reports" class="flex min-h-11 items-center gap-2 rounded-lg border border-slate-200 bg-white px-4 text-sm font-medium text-slate-700 hover:bg-slate-50"><ArrowUpRight size={17} />View reports</a><a href="/pos" class="flex min-h-11 items-center gap-2 rounded-lg bg-emerald-600 px-4 text-sm font-semibold text-white hover:bg-emerald-700"><Plus size={17} />New sale</a></div></section>
      <section class="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{#each stats as stat}<article class="rounded-xl border border-slate-200 border-t-2 border-t-emerald-500 bg-white p-4 shadow-sm"><div class="flex items-start justify-between"><p class="text-xs font-medium text-slate-600">{stat.label}</p><span class="h-2 w-2 rounded-full bg-emerald-500"></span></div><p class="mt-4 font-display text-2xl font-semibold tracking-tight text-slate-950">{stat.value}</p><p class="mt-2 text-[11px] font-medium text-slate-500">{stat.change}</p></article>{/each}</section>
      <section class="grid gap-6 xl:grid-cols-[1.5fr_1fr]">
        <article class="dashboard-sales overflow-hidden rounded-2xl border border-slate-200 bg-white"><div class="flex items-center justify-between border-b border-slate-100 px-5 py-4"><div><h3 class="font-display font-semibold text-slate-900">Recent sales</h3><p class="mt-1 text-xs text-slate-500">Latest invoices from your store</p></div><a href="/sales" class="text-sm font-semibold text-emerald-600 hover:text-emerald-700">View all</a></div><div class="overflow-x-auto"><table class="w-full min-w-[620px] text-left text-sm"><thead class="bg-slate-50 text-xs uppercase tracking-wide text-slate-400"><tr><th class="px-5 py-3 font-semibold">Invoice</th><th class="px-5 py-3 font-semibold">Customer</th><th class="px-5 py-3 font-semibold">Method</th><th class="px-5 py-3 font-semibold">Amount</th><th class="px-5 py-3 font-semibold">Status</th></tr></thead><tbody class="divide-y divide-slate-100">{#each visibleSales as sale}<tr class="hover:bg-slate-50"><td class="px-5 py-4 font-semibold text-slate-800"><span class="invoice-ref">{sale.id}</span><span class="mt-1 block text-xs font-normal text-slate-400">{sale.cashier}</span></td><td class="px-5 py-4 text-slate-600">{sale.customer}</td><td class="px-5 py-4 text-slate-600">{sale.method}</td><td class="px-5 py-4 font-semibold text-slate-800">{sale.amount}</td><td class="px-5 py-4"><span class="rounded-full px-2.5 py-1 text-xs font-semibold {sale.status === 'Paid' ? 'bg-emerald-50 text-emerald-700' : 'bg-amber-50 text-amber-700'}">{sale.status}</span></td></tr>{:else}<tr><td colspan="5" class="px-3 py-4 text-sm text-slate-600">No sales recorded yet.</td></tr>{/each}</tbody></table></div><footer class="dashboard-sales-footer"><span>{recentSales.length ? (salesPage - 1) * salesPerPage + 1 : 0}–{Math.min(salesPage * salesPerPage, recentSales.length)} of {recentSales.length}</span><div><button disabled={salesPage <= 1} onclick={() => (salesPage = Math.max(1, salesPage - 1))}>Previous</button><span>{salesPage} / {salesPages}</span><button disabled={salesPage >= salesPages} onclick={() => (salesPage = Math.min(salesPages, salesPage + 1))}>Next</button></div></footer></article>
        <article class="rounded-2xl border border-slate-200 bg-white"><div class="flex items-center justify-between border-b border-slate-100 px-5 py-4"><div><h3 class="font-display font-semibold text-slate-900">Low stock alerts</h3><p class="mt-1 text-xs text-slate-500">Products that need restocking</p></div><Package size={18} class="text-rose-500" /></div><div class="divide-y divide-slate-100">{#each lowStock as item}<div class="flex items-center justify-between gap-3 px-5 py-4"><div class="min-w-0"><p class="truncate text-sm font-medium text-slate-800">{item.name}</p><p class="mt-1 text-xs text-slate-400">{item.sku} · Minimum {item.minimum}</p></div><span class="shrink-0 rounded-lg bg-rose-50 px-2.5 py-1.5 text-xs font-bold text-rose-600">{item.stock} left</span></div>{/each}</div><div class="border-t border-slate-100 p-4"><button class="min-h-11 w-full rounded-lg border border-slate-200 text-sm font-semibold text-slate-700 hover:bg-slate-50">Create restock request</button></div></article>
      </section>
    </div>
  </main>
</div>
