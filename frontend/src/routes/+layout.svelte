<script lang="ts">
  import '../app.css';
  import { page } from '$app/state';
  import AppSidebar from '$lib/components/AppSidebar.svelte';
  let { children } = $props();
  let showSidebar = $derived(page.url.pathname !== '/' && page.url.pathname !== '/pos' && page.url.pathname !== '/login');
</script>

{#if showSidebar}<AppSidebar />{/if}
<div class={showSidebar ? 'lg:pl-52' : ''}>{@render children()}</div>
