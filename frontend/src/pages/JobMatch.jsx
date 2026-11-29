import { useRef, useState } from 'react'
import { ArrowRight, BriefcaseBusiness, CheckCircle2, LoaderCircle, ScanSearch, FileText, Target, Upload, X } from 'lucide-react'
import { analyzerApi } from '../api/analyzer'
import { getApiError } from '../utils/apiErrors'

export default function JobMatch() {
  const [resumeText, setResumeText] = useState('')
  const [resumeFile, setResumeFile] = useState(null)
  const [resumeMode, setResumeMode] = useState('paste')
  const fileInputRef = useRef(null)
  const [jobDescription, setJobDescription] = useState('')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function compare(event) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setResult(null)
    try {
      const data = await analyzerApi.analyze({
        resume_text: resumeFile ? '' : resumeText.trim(),
        resume_file: resumeFile,
        job_description: jobDescription.trim(),
        mode: 'job_match',
      })
      setResult(data)
    } catch (requestError) {
      setError(getApiError(requestError))
    } finally {
      setLoading(false)
    }
  }

  function handleFileChange(event) {
    const file = event.target.files?.[0]
    if (!file) return
    const extension = file.name.split('.').pop()?.toLowerCase()
    if (!['pdf', 'docx'].includes(extension)) {
      setError('Choose a PDF or DOCX resume.')
      event.target.value = ''
      return
    }
    if (file.size > 5 * 1024 * 1024) {
      setError('Your resume must be 5 MB or smaller.')
      event.target.value = ''
      return
    }
    setError('')
    setResumeFile(file)
    setResumeText('')
  }

  function clearResumeFile() {
    setResumeFile(null)
    if (fileInputRef.current) fileInputRef.current.value = ''
  }

  return (
    <main className="job-match-page">
      <header className="page-title-row"><span className="page-icon"><Target size={20} /></span><div><span className="eyebrow">CAREER DEVELOPMENT</span><h1>Job match</h1></div></header>
      <div className="job-match-layout">
        <form className="account-form-card" onSubmit={compare}>
          <div className="account-form-heading"><span className="account-section-icon"><BriefcaseBusiness size={18} /></span><div><h2>Compare your experience</h2></div></div>
          <div className="field job-match-resume-field">
            <span id="job-match-resume-label">Your resume</span>
            <div className="job-match-source-switch" role="group" aria-labelledby="job-match-resume-label">
              <button type="button" className={resumeMode === 'paste' ? 'active' : ''} aria-pressed={resumeMode === 'paste'} onClick={() => { setResumeMode('paste'); clearResumeFile(); setError('') }}>Write or paste</button>
              <button type="button" className={resumeMode === 'upload' ? 'active' : ''} aria-pressed={resumeMode === 'upload'} onClick={() => { setResumeMode('upload'); setResumeText(''); setError('') }}>Upload resume</button>
            </div>
            {resumeMode === 'paste' ? (
              <textarea aria-label="Resume text" value={resumeText} onChange={(event) => setResumeText(event.target.value)} maxLength={20000} rows={13} placeholder="Paste your resume text here..." required={!resumeFile} />
            ) : (
              <div className="job-match-upload">
                <input ref={fileInputRef} id="job-match-resume-file" className="visually-hidden" type="file" accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document" onChange={handleFileChange} aria-describedby="job-match-upload-help" />
                {resumeFile ? (
                  <div className="job-match-file-selected" aria-live="polite">
                    <FileText size={19} aria-hidden="true" />
                    <span><strong>{resumeFile.name}</strong><small>{(resumeFile.size / 1024 / 1024).toFixed(2)} MB</small></span>
                    <button type="button" className="icon-button" onClick={clearResumeFile} aria-label="Remove selected resume"><X size={17} /></button>
                  </div>
                ) : (
                  <label className="job-match-upload-drop" htmlFor="job-match-resume-file">
                    <Upload size={22} aria-hidden="true" />
                    <strong>Choose a resume to upload</strong>
                    <span>PDF or DOCX · Maximum 5 MB</span>
                    <span className="job-match-upload-action">Browse files</span>
                  </label>
                )}
                <p id="job-match-upload-help" className="job-match-upload-help">Your document is processed for this comparison. Scanned or image-only PDFs are not supported.</p>
              </div>
            )}
          </div>
          <label className="field"><span>Job description</span><textarea value={jobDescription} onChange={(event) => setJobDescription(event.target.value)} maxLength={12000} rows={11} placeholder="Paste the complete job description..." required /></label>
          {error && <div className="form-error" role="alert">{error}</div>}
          <button className="button button-primary" type="submit" disabled={loading || (!resumeFile && !resumeText.trim()) || !jobDescription.trim()}>{loading ? <LoaderCircle className="spin" size={15} /> : <ScanSearch size={15} />} {loading ? 'Comparing your resume…' : 'Find my job match'} <ArrowRight size={15} /></button>
        </form>
        <section className="job-match-results">
          <div className="account-form-heading"><span className="account-section-icon"><FileText size={18} /></span><div><h2>Match results</h2></div></div>
          {loading ? <div className="empty-state"><LoaderCircle className="spin" size={24} /><h2>Reviewing role fit…</h2></div> : result ? <>
            <div className="job-match-score"><strong>{result.overall_score}<small>/100</small></strong><span>Resume alignment score</span></div>
            <p className="job-match-summary">{result.summary}</p>
            <div className="job-match-columns"><section><h3><CheckCircle2 size={15} /> Evidence found</h3>{result.skills_found.length ? <ul>{result.skills_found.map((item) => <li key={item}>{item}</li>)}</ul> : <p>No clearly evidenced skills were identified.</p>}</section><section><h3><Target size={15} /> Skills not evidenced</h3>{result.missing_job_skills.length ? <ul>{result.missing_job_skills.map((item) => <li key={item}>{item}</li>)}</ul> : <p>No missing skills were identified from the supplied text.</p>}</section></div>
            <section className="job-match-recommendations"><h3>Recommended next steps</h3><ul>{result.recommendations.map((item, index) => <li key={index}>{item}</li>)}</ul></section>
          </> : <div className="empty-state"><span className="empty-icon"><Target size={22} /></span><h2>Find your strongest fit</h2></div>}
        </section>
      </div>
    </main>
  )
}
