import React from "react";
import { styles } from "../styles";

export default function Header() {
  return (
    <header style={styles.header}>
      <div>
        <div style={styles.eyebrow}>JOGI RAG</div>
        <h1 style={styles.title}>Jogi lekérdező</h1>
        <p style={styles.subtitle}>
          Kérdezz a feltöltött jogszabályokból, és a rendszer válaszol a kontextus alapján.
        </p>
      </div>
    </header>
  );
}