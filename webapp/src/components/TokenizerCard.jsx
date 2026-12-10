import React, { useState } from "react";
import { styles } from "../styles";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export default function TokenizerCard() {
  const [text, setText] = useState("");
  const [tokenCount, setTokenCount] = useState(null);
  const [tokens, setTokens] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleTokenize() {
    if (!text.trim()) return;

    setLoading(true);
    setError("");
    setTokenCount(null);
    setTokens([]);

    try {
      const res = await fetch(`${API_URL}/tokenize`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ text }),
      });

      const raw = await res.text();

      if (!res.ok) {
        throw new Error(`HTTP ${res.status} - ${raw}`);
      }

      const data = JSON.parse(raw);
      setTokenCount(data.token_count);
      setTokens(data.tokens || []);
    } catch (err) {
      setError(`Hiba történt: ${err.message}`);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section style={styles.card}>
      <div style={styles.sectionHeader}>
        <h2 style={styles.sectionTitle}>Tokenizáló</h2>
      </div>

      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="Írj be egy szöveget tokenizáláshoz..."
        rows={5}
        style={styles.textarea}
      />

      <div style={styles.actions}>
        <div style={styles.hint}>A backend modelltokenizerét használja</div>
        <button
          onClick={handleTokenize}
          disabled={loading || !text.trim()}
          style={{
            ...styles.button,
            ...(loading || !text.trim() ? styles.buttonDisabled : {}),
          }}
        >
          {loading ? "Tokenizálás..." : "Tokenizálás"}
        </button>
      </div>

      {error && (
        <div style={{ marginTop: 16, color: "#991b1b" }}>
          {error}
        </div>
      )}

      {tokenCount !== null && (
        <div style={{ marginTop: 20 }}>
          <div style={{ fontWeight: 600, marginBottom: 10 }}>
            Tokenek száma: {tokenCount}
          </div>

          <div style={styles.tokensWrap}>
            {tokens.map((token, idx) => (
              <span key={idx} style={styles.tokenChip}>
                {token}
              </span>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}