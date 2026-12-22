import { useEffect, useState } from 'react'
import './App.css'

const API = 'http://127.0.0.1:8000'

type ClaimSummary = { claim_id: string; product: string; claim_type: string; claimed_amount: number; age: number }
type ClaimDetail = ClaimSummary & { claimant_statement: string; guard_codes: string[]; policy: Record<string, unknown>; documents_received: string[] }
type Triage = { claim_id: string; decision: string; payout_amount: number; primary_clause: string; cited_clauses: string[]; missing_documents: string[]; fraud_indicators: string[]; rationale: string; status: string; thread_id: string }

const stages = ['Loading claim', 'Screening evidence', 'Checking fraud', 'Retrieving clauses', 'Assessing', 'Settling']

function App() {
  const [claims, setClaims] = useState<ClaimSummary[]>([])
  const [selected, setSelected] = useState<ClaimDetail | null>(null)
  const [triage, setTriage] = useState<Triage | null>(null)
  const [productFilter, setProductFilter] = useState('ALL')
  const [search, setSearch] = useState('')
  const [busy, setBusy] = useState(false)
  const [stage, setStage] = useState(-1)
  const [reviewer, setReviewer] = useState('Samir Rao')
  const [note, setNote] = useState('')
  const [override, setOverride] = useState('')
  const [error, setError] = useState('')
  const [health, setHealth] = useState<{ status: string; checks: Record<string, boolean> } | null>(null)

  useEffect(() => {
    fetch(`${API}/claims`).then(r => r.json()).then(setClaims).catch(() => setError('Could not connect to the API'))
    fetch(`${API}/health`).then(r => r.json()).then(setHealth).catch(() => setHealth(null))
  }, [])

  async function openClaim(claimId: string) {
    setTriage(null); setStage(-1); setError('')
    const detail = await fetch(`${API}/claims/${claimId}`).then(r => r.json())
    setSelected(detail)
  }

  async function runTriage() {
    if (!selected) return
    setBusy(true); setError(''); setTriage(null)
    for (let i = 0; i < stages.length; i++) { setStage(i); await new Promise(resolve => setTimeout(resolve, 180)) }
    try {
      const result = await fetch(`${API}/claims/${selected.claim_id}/triage/run`, { method: 'POST' }).then(r => r.json())
      setTriage(result); setStage(stages.length)
    } catch { setError('Triage stopped safely. Retry this claim.') }
    finally { setBusy(false) }
  }

  async function approve(approve: boolean) {
    if (!triage) return
    setBusy(true)
    const payload = { approve, reviewer, note, payout_override: override ? Number(override) : null }
    try {
      const result = await fetch(`${API}/approvals/${triage.thread_id}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) }).then(r => r.json())
      setTriage(result)
    } catch { setError('Approval could not be recorded.') }
    finally { setBusy(false) }
  }

  const visible = claims.filter(c => (productFilter === 'ALL' || c.product === productFilter) && c.claim_id.toLowerCase().includes(search.toLowerCase()))

  return (
    <main className="shell">
      <aside className="rail">
        <div className="brand"><span className="brand-mark">CS</span><div><strong>ClaimSense</strong><small>Claims operations</small></div></div>
        <div className="workspace-label">Operations</div>
        <nav>
          <button className="nav-active"><span className="nav-icon">01</span><span>Open queue</span><b>{claims.length}</b></button>
          <button><span className="nav-icon">02</span><span>Outbox</span></button>
          <button><span className="nav-icon">03</span><span>Reports</span></button>
        </nav>
        <div className="checkpoint-panel">
          <p>System checkpoints</p>
          <div className="checkpoint"><span className={health?.checks.data_loaded ? 'check on' : 'check'}>{health?.checks.data_loaded ? '✓' : '•'}</span><div><strong>Data loaded</strong><small>{health?.checks.data_loaded ? 'Generated claims available' : 'Waiting for data'}</small></div></div>
          <div className="checkpoint"><span className={health?.checks.mcp_reachable ? 'check on' : 'check'}>{health?.checks.mcp_reachable ? '✓' : '•'}</span><div><strong>MCP connected</strong><small>{health?.checks.mcp_reachable ? 'Read and write tools ready' : 'Service unavailable'}</small></div></div>
          <div className="checkpoint"><span className={health?.checks.llm_key_present ? 'check on' : 'check warning'}>{health?.checks.llm_key_present ? '✓' : '!'}</span><div><strong>OpenAI key</strong><small>{health?.checks.llm_key_present ? 'API key configured' : 'Key not configured'}</small></div></div>
        </div>
        <div className="handler"><span>SR</span><div><strong>{reviewer}</strong><small>Licensed handler</small></div><button title="Handler menu">•••</button></div>
      </aside>

      <section className="queue-panel">
        <header className="panel-header"><div><p>Claim management</p><h1>Open queue</h1></div><button className="icon-button" title="Refresh queue" onClick={() => fetch(`${API}/claims`).then(r => r.json()).then(setClaims)}>↻</button></header>
        <div className="queue-summary"><div><strong>{visible.length}</strong><span>Visible claims</span></div><div><strong>{claims.filter(c => c.age >= 30).length}</strong><span>Over 30 days</span></div></div>
        <div className="toolbar"><label className="search-field"><span>⌕</span><input aria-label="Search claims" placeholder="Search claim ID" value={search} onChange={e => setSearch(e.target.value)} /></label><select aria-label="Filter product" value={productFilter} onChange={e => setProductFilter(e.target.value)}><option value="ALL">All products</option><option value="MOTOR">Motor</option><option value="HOME">Home</option><option value="TRAVEL">Travel</option></select></div>
        <div className="claim-list">
          {visible.map(claim => <button key={claim.claim_id} className={`claim-row ${selected?.claim_id === claim.claim_id ? 'active' : ''}`} onClick={() => openClaim(claim.claim_id)}><div className="claim-main"><span className={`product ${claim.product.toLowerCase()}`}>{claim.product}</span><strong>{claim.claim_id}</strong><small>{claim.claim_type.replaceAll('_', ' ')}</small></div><div className="claim-meta"><strong>₹{claim.claimed_amount.toLocaleString('en-IN')}</strong><small>{claim.age}d old</small></div></button>)}
        </div>
      </section>

      <section className="detail-panel">
        {!selected ? <div className="empty"><span>CS</span><h2>Select a claim</h2><p>Choose an open claim to begin triage.</p></div> : (
          <>
            <header className="detail-header"><div className="detail-heading"><span className={`product ${selected.product.toLowerCase()}`}>{selected.product}</span><div><p>Claim</p><h1>{selected.claim_id}</h1><small>{selected.claim_type.replaceAll('_', ' ')}</small></div></div><button className="primary" onClick={runTriage} disabled={busy}><span>{busy ? 'Analyzing' : triage ? 'Run again' : 'Start triage'}</span><b>→</b></button></header>
            <div className="stage-track" aria-label="Triage checkpoints">{stages.map((s, i) => <span key={s} className={busy && i <= stage ? 'done' : triage && i < stages.length ? 'completed' : ''}><i>{busy && i <= stage || triage ? '✓' : i + 1}</i>{s}</span>)}</div>
            {error && <div className="error">{error}</div>}

            <div className="detail-grid">
              <article className="statement"><div className="section-title"><div><p>Evidence</p><h2>Claimant statement</h2></div>{selected.guard_codes.length > 0 && <span className="guard">Guardrail active</span>}</div><p>{selected.claimant_statement}</p>{selected.guard_codes.map(code => <span className="code-tag" key={code}>{code.replaceAll('_', ' ')}</span>)}</article>
              <aside className="facts"><h2>Claim facts</h2><dl><div><dt>Claimed</dt><dd>₹{selected.claimed_amount.toLocaleString('en-IN')}</dd></div><div><dt>Documents</dt><dd>{selected.documents_received.length} received</dd></div><div><dt>Policy period</dt><dd>{String(selected.policy.inception_date)} – {String(selected.policy.expiry_date)}</dd></div></dl></aside>
            </div>

            {triage && <section className="recommendation">
              <div className="recommendation-head"><div><small>Recommendation</small><h2 className={`decision ${triage.decision.toLowerCase()}`}>{triage.decision.replaceAll('_', ' ')}</h2></div>{triage.decision === 'COVERED' && <div className="payout"><small>Calculated payout</small><strong>₹{triage.payout_amount.toLocaleString('en-IN')}</strong></div>}</div>
              <p className="rationale">{triage.rationale}</p>
              <div className="clause-list"><small>Primary & supporting clauses</small>{triage.cited_clauses.map(id => <div className="clause" key={id}><b>{id}</b><span>{id === triage.primary_clause ? 'Primary clause' : 'Policy clause'}</span></div>)}</div>
              {triage.missing_documents.length > 0 && <div className="missing"><strong>Missing documents</strong>{triage.missing_documents.map(doc => <span key={doc}>{doc}</span>)}</div>}
              {triage.fraud_indicators.length > 0 && <div className="fraud"><strong>Fraud indicators</strong>{triage.fraud_indicators.map(flag => <span key={flag}>{flag.toUpperCase()}</span>)}</div>}

              {triage.status === 'awaiting_approval' && <div className="approval"><div className="approval-head"><div><small>Human approval required</small><strong>Review exact action</strong></div><span>Not yet written</span></div><label>Reviewer<input value={reviewer} onChange={e => setReviewer(e.target.value)} /></label>{triage.decision === 'COVERED' && <label>Payout override<input type="number" placeholder={String(triage.payout_amount)} value={override} onChange={e => setOverride(e.target.value)} /></label>}<label>Approval note<textarea value={note} onChange={e => setNote(e.target.value)} placeholder="Required for edits or rejection" /></label><div className="approval-actions"><button className="reject" onClick={() => approve(false)} disabled={busy}>Reject</button><button className="approve" onClick={() => approve(true)} disabled={busy || !reviewer.trim()}>Approve & {triage.decision === 'COVERED' ? 'record payout' : 'record action'}</button></div></div>}
              {triage.status !== 'awaiting_approval' && <div className="outcome">Outcome: <strong>{triage.status.replaceAll('_', ' ')}</strong></div>}
            </section>}
          </>
        )}
      </section>
    </main>
  )
}

export default App
