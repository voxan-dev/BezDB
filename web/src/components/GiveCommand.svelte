<script>
  // The Bezgelor GM chat command that puts this item into your bag, with a copy button.
  import { tx } from '../lib/i18n.js';
  let { id } = $props();
  let done = $state(false);
  const cmd = $derived(`/c item add ${id}`);
  async function copy() {
    try { await navigator.clipboard.writeText(cmd); done = true; setTimeout(() => (done = false), 1500); } catch { /* clipboard blocked: text stays selectable */ }
  }
</script>

<span class="give" title={tx('GM-Befehl auf Bezgelor: Gegenstand in die Tasche legen', 'Bezgelor GM command: put the item in your bag', 'Commande MJ Bezgelor : mettre l’objet dans le sac')}>
  <code>{cmd}</code>
  <button onclick={copy}>{done ? tx('Kopiert', 'Copied', 'Copié') : tx('Kopieren', 'Copy', 'Copier')}</button>
</span>

<style>
  .give { display: inline-flex; align-items: stretch; border: 1px solid var(--line); border-radius: var(--r); overflow: hidden; }
  code { font-family: var(--mono); font-size: .8rem; padding: .3rem .55rem; background: var(--surface-2); color: var(--text-2); user-select: all; }
  button { background: var(--surface-3); border: 0; border-left: 1px solid var(--line); color: var(--text-2); padding: 0 .6rem; cursor: pointer; font-size: .82rem; }
  button:hover { color: var(--text); }
</style>
