import type { Api } from './api';
import { clear, h } from './dom';

const purposes = ['own-current', 'own-legacy', 'own-docs', 'research-docs', 'third-party',
  'data', 'logs/transcripts', 'exclude'];

// Like the Sources list, the folder list shows what is waiting by default; decided cards
// move to their own filter instead of staying in the queue. Kept across re-renders.
let folderFilter: 'waiting' | 'accepted' = 'waiting';

function formatFolderError(err: unknown): string {
  const raw = err instanceof Error ? err.message : String(err ?? 'Folder operation failed.');
  const stripped = raw
    .replace(/^(?:facts|capture|evidence):\s*/i, '')
    .replace(/^(?:FOLDER_REFERENCE|GEOGRAPHER_UNAVAILABLE):\s*/i, '')
    .trim();
  if (/\[WinError 2\]|FileNotFoundError|cannot find the path|no such file or directory/i.test(stripped)) {
    return 'Folder not found. Check that the folder path exists on this computer.';
  }
  return stripped ? stripped[0].toUpperCase() + stripped.slice(1) : 'Folder operation failed.';
}

/** The person's second trust tier. Suggestions and drafts never accept themselves.
 * `notice` is shown in the status line after a re-render; `onDecided` lets the host
 * refresh its waiting counts once a card has been accepted. */
export async function folderReview(api: Api, container: HTMLElement, notice = '',
                                   onDecided: () => void = () => {}): Promise<void> {
  const out = await api.get('/api/folders');
  const rerender = (message = '') => folderReview(api, container, message, onDecided);
  const status = h('p', {role:'status'}, notice);
  const filter = h('select', {'aria-label':'Which folders', onchange: () => {
    folderFilter = filter.value as typeof folderFilter; void rerender();
  }}, h('option', {value:'waiting'}, 'Waiting for a person'), h('option', {value:'accepted'}, 'Accepted')) as HTMLSelectElement;
  filter.value = folderFilter;
  const source = h('input', {type:'text', class:'folder-path-input', 'aria-label':'Folder to survey', placeholder:'Full path to an attached source folder'}) as HTMLInputElement;
  const scan = h('button', {type:'button', class:'ghost', disabled:!out.enabled, onclick: async () => {
    if (!source.value.trim()) { status.textContent = 'Enter or paste a folder path first.'; source.focus(); return; }
    (scan as HTMLButtonElement).disabled = true; status.textContent = 'Surveying metadata…';
    try { await api.post('/api/folders/survey', {path:source.value.trim()}); await rerender(); }
    catch (e) { status.textContent = formatFolderError(e); }
    finally { (scan as HTMLButtonElement).disabled = false; }
  }}, 'Survey folders');
  const refused = out.credential_refusals ?? {count:0, paths:[]};
  const all = (out.cards ?? []) as any[];
  const waitingCount = all.filter(c => c.status !== 'accepted').length;
  const selected = new Set<string>();
  const approveBatch = h('button', {type:'button', class:'ghost', disabled: true,
    title: 'Select one or more waiting folder cards first',
    onclick: async () => {
    if (!selected.size) { status.textContent='Select folder cards first.'; return; }
    try {
      await api.post('/api/folders/approve-batch', {items:[...selected]});
      status.textContent='Selected for the description batch: start it in Staging. Nothing is decided yet; each folder is still accepted on its own.';
    } catch(e) { status.textContent=formatFolderError(e); }
  }}, 'Select for the description batch') as HTMLButtonElement;
  const syncBatchButtons = () => {
    approveBatch.disabled = selected.size === 0;
  };
  // Agent-mode orchestration: accept every unambiguous, sensitivity-checked card as suggested.
  const acceptPolicy = h('button', {type:'button', class:'ghost',
    disabled: !out.enabled || waitingCount === 0,
    title: !out.enabled ? 'Geo-Grapher must be enabled to run policy acceptance.'
      : waitingCount === 0 ? 'No waiting folder cards to accept.'
      : 'Library promotion mode must be agent. Sensitive, unchecked, data and log folders stay for you.',
    onclick: async () => {
      if (!source.value.trim()) { status.textContent = 'Enter the surveyed folder first.'; source.focus(); return; }
      status.textContent = 'Accepting unambiguous folders…';
      try {
        const out = await api.post('/api/folders/accept-policy', {root: source.value.trim()});
        onDecided();
        await rerender(`Accepted ${out.accepted.length} as suggested; ${out.held.length} held for you.`);
      } catch (e) { status.textContent = formatFolderError(e); }
    }}, 'Accept unambiguous folders') as HTMLButtonElement;
  clear(container, h('h2', {}, 'Folder purposes'),
    h('p', {class:'note'}, 'Suggestions are not decisions. Accept each folder to assign its graph and access. Attached sources always remain read-only.'),
    !out.enabled ? h('p', {class:'note'}, 'Geo-Grapher is disabled. An operator can enable the pinned installed wheel for this library.') : null,
    h('div', {class:'view-head'}, source, scan, approveBatch, acceptPolicy),
    h('div', {class:'folder-toolbar'}, filter, status),
    refused.count > 0
      ? h('details', {}, h('summary', {}, `${refused.count} credential-like paths refused — names only`),
          h('ul', {}, (refused.paths as string[]).map(path => h('li', {}, path))))
      : h('p', {class:'dim'}, 'No credential-like paths detected.'));
  const cards = h('div', {class:'folder-cards'}); container.append(cards);
  // Subfolders whose suggestion is inherited from a parent are covered by that parent's
  // decision: shown collapsed, and still individually acceptable to override one.
  const covered = all.filter(c => c.inherited && c.status !== 'accepted' && !c.decision);
  const inheritedCards = h('div', {class:'folder-cards'});
  if (covered.length) container.append(h('details', {class:'inherited-folders'},
    h('summary', {}, `${covered.length} subfolders inherit their parent's suggestion — covered by the parent's decision; open to override one`),
    inheritedCards));
  const shown = all.filter(c => (c.status === 'accepted') === (folderFilter === 'accepted'));
  const pageSize = 50;
  let visibleCount = 0;
  let showNextPage: () => void = () => {};
  const pageStatus = h('p', {class:'dim', 'aria-live':'polite'});
  const more = h('button', {type:'button', class:'ghost', onclick:() => showNextPage()}, 'Show next 50 folders') as HTMLButtonElement;
  const appendCard = (card: any): void => {
    const accepted = card.status === 'accepted';
    const article = h('article', {class:'folder-card', 'aria-label':card.path});
    const include = h('input', {type:'checkbox', 'aria-label':`Select ${card.path} for the description batch`,
      disabled:accepted || card.sensitivity?.sensitivity==='review_required',
      onchange:(event:Event)=>{
        if((event.target as HTMLInputElement).checked)selected.add(card.id);
        else selected.delete(card.id);
        syncBatchButtons();
      }});
    const purpose = h('select', {'aria-label':'Purpose'}, purposes.map(p => h('option', {value:p}, p))) as HTMLSelectElement;
    purpose.value = card.decision?.purpose ?? card.suggested_purpose;
    const authorship = h('select', {'aria-label':'Authorship'},
      h('option', {value:''}, 'Choose authorship'),
      ...['owner_created', 'generated', 'third_party'].map(value => h('option', {value}, value))) as HTMLSelectElement;
    const derived: Record<string, string> = {'own-current':'owner_created', 'own-legacy':'owner_created',
      'own-docs':'owner_created', 'research-docs':'third_party', 'third-party':'third_party'};
    const updateAuthorship = () => {
      authorship.value = derived[purpose.value] ?? '';
      authorship.disabled = accepted || purpose.value === 'exclude' || !!derived[purpose.value];
    };
    updateAuthorship();
    if (!derived[purpose.value] && card.decision?.authorship) authorship.value = card.decision.authorship;
    purpose.addEventListener('change', updateAuthorship);
    const graph = h('input', {type:'text', 'aria-label':'Graph', maxlength:120}) as HTMLInputElement;
    graph.value = card.decision?.graph ?? card.suggested_graph;
    const description = h('textarea', {class:'f', 'aria-label':'Brief description', rows:2, maxlength:400}) as HTMLTextAreaElement;
    description.value = card.decision?.description ?? card.description.text;
    // One meaning per state, from the Core (W-FOL-05): selected for the batch is not decided.
    const outcome = h('p', {role:'status'}, card.state_label ?? (accepted ? 'Decided and applied' : 'Waiting for a decision'));
    const accept = h('button', {type:'button', class:'primary', disabled:accepted, onclick: async () => {
      (accept as HTMLButtonElement).disabled = true; outcome.textContent = 'Applying the reviewed decision…';
      try {
        await api.post('/api/folders/accept', {id:card.id, folder_fingerprint:card.folder_fingerprint,
          purpose:purpose.value, graph:graph.value, description:description.value,
          authorship:authorship.value || null});
        onDecided();
        await rerender(`Accepted ${card.path}. It now appears under Accepted.`);
      } catch (e) { outcome.textContent = formatFolderError(e); (accept as HTMLButtonElement).disabled = false; }
    }}, 'Accept folder decision');
    const draftStatus = h('p', {class:'note'}, accepted ? 'Person-reviewed description' :
      card.description.state === 'model_draft' ? 'Draft — not accepted' : 'Awaiting a model draft — no model called');
    const approval = h('input', {type:'checkbox', 'aria-label':'Approve one paid folder draft'}) as HTMLInputElement;
    const draft = h('button', {type:'button', class:'ghost', disabled:accepted || !out.drafting_available, onclick: async () => {
      if (!approval.checked) { outcome.textContent = 'Approve the bounded model call first.'; return; }
      (draft as HTMLButtonElement).disabled = true;
      try {
        const updated = await api.post('/api/folders/draft', {id:card.id, approve_spend:true});
        description.value = updated.description.text; draftStatus.textContent = 'Draft — not accepted';
        outcome.textContent = 'Draft staged for your review'; approval.checked = false;
      } catch (e) { outcome.textContent = formatFolderError(e); }
      finally { (draft as HTMLButtonElement).disabled = accepted || !out.drafting_available; }
    }}, 'Draft from inventory metadata');
    article.append(h('h3', {}, card.path), h('label', {}, include, ' Select for the description batch'),
      h('p', {class:'dim'}, card.source_root),
      h('p', {class:'note'}, 'Inventory metadata observed; content not examined.'),
      h('p', {}, `${card.bytes.toLocaleString()} bytes · ` + Object.entries(card.file_counts).map(([kind, n]) => `${kind}: ${n}`).join(' · ')),
      h('p', {class:'note'}, (card.reasons as string[]).join('; ')),
      h('label', {}, 'Purpose ', purpose), h('label', {}, 'Authorship ', authorship),
      h('label', {}, 'Graph ', graph), draftStatus,
    // The Core decides which folders can be queued (folder_overview's `queueable`), so the button and
    // the queue tool agree on every surface: own-docs was accepted by the tool but hidden here (M1a).
    ...(card.queueable === true ? [h('button', {type:'button', class:'ghost',
      title:'Queue the documents of this reference folder for intake as Sources (no model call until processing)',
      onclick: async () => {
        try {
          const root = card.path === '.' ? card.source_root : `${card.source_root}/${card.path}`;
          const out = await api.post('/api/folders/sources', {folder: root, limit: 200});
          outcome.textContent = `Queued ${out.queued} of ${out.documents} documents as Sources; ${out.remaining} remaining.`;
        } catch (e) { outcome.textContent = formatFolderError(e); }
      }}, 'Queue documents as Sources')] : []),
      h('label', {}, 'Brief description ', description),
      h('details', {}, h('summary', {}, 'Optional model draft'),
        h('p', {}, out.drafting_available
          ? 'Drafting is approved for this library ([folders] production_drafting). It checks inventory arithmetic and sensitivity; source text is never sent, and each draft is a paid Clerk call you approve below.'
          : 'Production drafting is disabled pending owner approval of a qualified Clerk. Drafting checks inventory arithmetic and sensitivity; source text is never sent.'),
        h('label', {}, approval, ' Approve one paid folder draft'), draft), outcome, accept);
    (covered.includes(card) ? inheritedCards : cards).append(article);
  };
  showNextPage = () => {
    const end = Math.min(visibleCount + pageSize, shown.length);
    while (visibleCount < end) appendCard(shown[visibleCount++]);
    pageStatus.textContent = `Showing ${visibleCount} of ${shown.length} folders.`;
    more.hidden = visibleCount >= shown.length;
  };
  showNextPage();
  if (shown.length > pageSize) container.append(pageStatus, more);
  if (!all.length) container.append(h('p', {class:'dim'}, 'No folder cards yet. Survey an attached content root to stage its suggestions.'));
  else if (!shown.length) container.append(h('p', {class:'dim'}, folderFilter === 'waiting'
    ? `0 waiting. Nothing here. ${all.length} accepted: choose Accepted to see them.` : 'No accepted folders yet.'));
}
