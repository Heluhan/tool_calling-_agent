import { useState } from 'react'
import axios from 'axios'
import './App.css'

function App() {
  const [input, setInput] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const handleExecute = async () => {
    if (!input.trim()) return

    setLoading(true)
    setError(null)
    setResult(null)

    try {
      const response = await axios.post('http://localhost:8000/api/agent-execute', {
        query: input
      })
      setResult(response.data)
    } catch (err) {
      console.error(err)
      setError('Failed to execute agent. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="container">
      <h1>🤖 Smart Tool Calling Agent</h1>
      
      <div className="input-section">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask me anything! e.g., 'What time is it?' or 'Search Wikipedia for LLM'"
          rows={4}
        />
        <button onClick={handleExecute} disabled={loading}>
          {loading ? 'Processing...' : 'Execute'}
        </button>
      </div>

      {error && <div className="error">{error}</div>}

      {result && (
        <div className="result-section">
          <div className="result-item">
            <h3>🤔 Thought Process:</h3>
            <p>{result.thought || "No explicit thought process returned."}</p>
          </div>

          {result.tool_used && (
            <>
              <div className="result-item">
                <h3>🔧 Tool Call:</h3>
                <code>{result.tool_used}</code>
              </div>

              <div className="result-item">
                <h3>📥 Tool Input:</h3>
                <pre>{JSON.stringify(result.tool_input, null, 2)}</pre>
              </div>
            </>
          )}

          <div className="result-item">
            <h3>✅ Execution Result:</h3>
            <div className="output-content">
              {result.output}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default App
