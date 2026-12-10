import React from "react";
import { styles } from "../styles";

function formatValidity(validFrom, validTo) {
  if (!validFrom && !validTo) return "Nincs megadott hatályosság";
  if (validFrom && validTo) return `Hatályos: ${validFrom} – ${validTo}`;
  if (validFrom) return `Hatályos ettől: ${validFrom}`;
  return `Hatályos eddig: ${validTo}`;
}

export default function DocumentsCard({ documents, loading, error }) {
  return (
    <section style={styles.card}>
      <div style={styles.sectionHeader}>
        <h2 style={styles.sectionTitle}>Feldolgozott dokumentumok</h2>
        <span style={styles.badge}>
          {loading ? "Betöltés..." : `${documents.length} db`}
        </span>
      </div>

      <p style={styles.documentsIntro}>
        Az alábbi dokumentumokból tudsz kérdezni.
      </p>

      {error && <div style={styles.errorText}>{error}</div>}

      {!loading && !error && documents.length === 0 && (
        <div style={styles.documentsEmpty}>Nincs feldolgozott dokumentum.</div>
      )}

      {!loading && !error && documents.length > 0 && (
        <div style={styles.documentsList}>
          {documents.map((doc) => (
            <div key={doc.id} style={styles.documentItem}>
              <div style={styles.documentTitle}>{doc.title}</div>

              {doc.source_file_name && (
                <div style={styles.documentMeta}>
                  Fájl: {doc.source_file_name}
                </div>
              )}

              <div style={styles.documentMeta}>
                {formatValidity(doc.valid_from, doc.valid_to)}
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}