import { useEffect, useRef, useState } from 'react'
import type { RefObject, FormEvent } from 'react'
import BpmnJS from 'bpmn-js/lib/Viewer'

function useBpmn(containerRef: RefObject<HTMLDivElement>, onZoom?: (z:number)=>void) {
  const viewerRef = useRef<BpmnJS | null>(null)
  const importXml = async (xml: string) => {
    if (!containerRef.current) return
    if (!viewerRef.current) {
      viewerRef.current = new BpmnJS({ container: containerRef.current })
    }
    await viewerRef.current.importXML(xml)
    const canvas = viewerRef.current.get('canvas')
    canvas.zoom('fit-viewport')
    if (onZoom) onZoom(canvas.zoom())
  }
  useEffect(() => {
    const el = containerRef.current
    if (!el) return
    const onWheel = (e: WheelEvent) => {
      if (!viewerRef.current) return
      // Allow normal scrolling; use Ctrl/Cmd + wheel for zoom
      if (!(e.ctrlKey || e.metaKey)) return
      e.preventDefault()
      const canvas: any = viewerRef.current.get('canvas')
      const rect = el.getBoundingClientRect()
      const cx = e.clientX - rect.left
      const cy = e.clientY - rect.top
      const current = canvas.zoom()
      const delta = e.deltaY > 0 ? 0.9 : 1.1
      const next = Math.max(0.2, Math.min(5, current * delta))
      canvas.zoom(next, { x: cx, y: cy })
      if (onZoom) onZoom(canvas.zoom())
    }
    const onMouseDown = (e: MouseEvent) => {
      if (!viewerRef.current) return
      const handTool: any = viewerRef.current.get('handTool')
      if (handTool && e.button === 0) handTool.activateMouse(e)
    }
    el.addEventListener('wheel', onWheel, { passive: false })
    el.addEventListener('mousedown', onMouseDown)
    return () => {
      el.removeEventListener('wheel', onWheel as any)
      el.removeEventListener('mousedown', onMouseDown as any)
    }
  }, [containerRef])
  const fit = () => {
    if (!viewerRef.current) return
    const canvas = viewerRef.current.get('canvas')
    canvas.zoom('fit-viewport')
    if (onZoom) onZoom(canvas.zoom())
  }
  const zoomIn = () => {
    if (!viewerRef.current) return
    const canvas: any = viewerRef.current.get('canvas')
    const z = canvas.zoom()
    canvas.zoom(Math.min(5, z * 1.1))
    if (onZoom) onZoom(canvas.zoom())
  }
  const zoomOut = () => {
    if (!viewerRef.current) return
    const canvas: any = viewerRef.current.get('canvas')
    const z = canvas.zoom()
    canvas.zoom(Math.max(0.2, z / 1.1))
    if (onZoom) onZoom(canvas.zoom())
  }
  const setZoom = (val: number) => {
    if (!viewerRef.current) return
    const canvas: any = viewerRef.current.get('canvas')
    canvas.zoom(val)
    if (onZoom) onZoom(canvas.zoom())
  }
  return { importXml, fit, zoomIn, zoomOut, setZoom }
}

export default function App() {
  const [busy, setBusy] = useState(false)
  const [steps, setSteps] = useState<any[]>([])
  const [error, setError] = useState<string | null>(null)
  const [title, setTitle] = useState<string>('Process')
  const [text, setText] = useState<string>('')
  const [bpmn, setBpmn] = useState<string>('')
  const [zoom, setZoom] = useState<number>(1)
  const containerRef = useRef<HTMLDivElement>(null)
  const { importXml, fit, setZoom: setZoomLevel } = useBpmn(containerRef, setZoom)

  const apiBase = (import.meta as any).env.VITE_API_BASE || '/api'

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setError(null)
    setBusy(true)
    try {
      const form = new FormData()
      if (text.trim()) {
        form.append('text', text)
      }
      form.append('title', title)
      const res = await fetch(`${apiBase}/convert`, { method: 'POST', body: form })
      if (!res.ok) throw new Error('Conversion failed')
      const data = await res.json()
      setSteps(data.steps || [])
      setBpmn(data.bpmn || '')
      await importXml(data.bpmn)
    } catch (err: any) {
      setError(err.message || 'Error')
    } finally {
      setBusy(false)
    }
  }

  const allowed = [
    'application/pdf',
    'text/plain',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
  ]
  const isAllowedFile = (f: File) => {
    const name = f.name.toLowerCase()
    const okType = allowed.includes(f.type)
    const okExt = name.endsWith('.pdf') || name.endsWith('.txt') || name.endsWith('.docx')
    return okType || okExt
  }

  const onFile = async (file: File) => {
    setError(null)
    setBusy(true)
    try {
      if (!isAllowedFile(file)) {
        throw new Error('Unsupported file type. Please upload .docx, .txt, or .pdf')
      }
      const form = new FormData()
      form.append('file', file)
      form.append('title', title)
      const res = await fetch(`${apiBase}/convert`, { method: 'POST', body: form })
      if (!res.ok) {
        let msg = 'Conversion failed'
        try { const j = await res.json(); msg = j.detail || msg } catch (e) { void e }
        throw new Error(msg)
      }
      const data = await res.json()
      setSteps(data.steps || [])
      setBpmn(data.bpmn || '')
      await importXml(data.bpmn)
    } catch (err: any) {
      setError(err.message || 'Error')
    } finally {
      setBusy(false)
    }
  }

  const downloadBpmn = () => {
    if (!bpmn) return
    const blob = new Blob([bpmn], { type: 'application/xml' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${title || 'process'}.bpmn`
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="page">
      <header className="hero">
        <h1>✨ SOP → BPMN</h1>
        <p>Paste SOP text or upload a .docx and preview the BPMN</p>
      </header>

      <section className="controls">
        <form onSubmit={onSubmit} className="form">
          <input value={title} onChange={e => setTitle(e.target.value)} placeholder="Process title" />
          <button disabled={busy} type="submit">Convert Text</button>
        </form>
        <div className="uploader" onDragOver={(e)=>{e.preventDefault()}} onDrop={(e)=>{e.preventDefault(); const f=e.dataTransfer.files[0]; if (f) onFile(f)}}>
          <input id="file" type="file" accept=".docx,.txt,.pdf,application/pdf,text/plain,application/vnd.openxmlformats-officedocument.wordprocessingml.document" onChange={e=>{const f=e.target.files?.[0]; if (f) onFile(f)}} />
          <label htmlFor="file">Drop or choose a .docx, .txt, or .pdf</label>
        </div>
        <div className="actions">
          <button type="button" onClick={downloadBpmn} disabled={!bpmn} className="cta">Download BPMN</button>
        </div>
        {error && <div className="error">{error}</div>}
      </section>

      <section className="panes">
        <div className="left">
          <textarea value={text} onChange={e=>setText(e.target.value)} placeholder={`Receive customer support email.\nCheck if the issue is billing-related.\nIf yes, assign to Billing Queue.\nIf no, assign to General Support Queue.\nSend acknowledgment email to customer.\nClose the triage step.`} />
          <div className="steps">
            <h3>Steps</h3>
            <ul>
              {steps.map((s, i)=> (
                <li key={i}><span className={`pill ${s.kind}`}>{s.kind}</span> {s.text}</li>
              ))}
            </ul>
          </div>
        </div>
        <div className="right">
          <div className="viewer" ref={containerRef} />
          <div className="zoomControl">
            <span className="val">{Math.round(zoom*100)}%</span>
            <input type="range" min={0.2} max={3} step={0.05} value={zoom}
                   onChange={e=> setZoomLevel(parseFloat(e.target.value))} />
            <button type="button" className="fitBtn" title="Fit to view" onClick={fit}>Fit</button>
          </div>
        </div>
      </section>
      <footer className="foot">Built with ❤️ using bpmn.io</footer>
    </div>
  )
}
