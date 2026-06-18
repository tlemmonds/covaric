import React, { useState } from "react";

// A list card with display + inline-edit modes for a named entity (project or
// model). Display shows title, optional description, a subtitle node, and
// Edit/Delete actions; clicking the card body opens it. Edit swaps in
// name + description inputs that call onSave({name, description}).
export default function EntityCard({ title, subtitle, description, onOpen, onSave, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(title);
  const [desc, setDesc] = useState(description || "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  function startEdit(e) {
    e.stopPropagation();
    setName(title);
    setDesc(description || "");
    setError("");
    setEditing(true);
  }

  async function save(e) {
    e.preventDefault();
    e.stopPropagation();
    if (!name.trim()) return;
    setBusy(true);
    setError("");
    try {
      await onSave({ name: name.trim(), description: desc });
      setEditing(false);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (editing) {
    return (
      <li className="card editing" onClick={(e) => e.stopPropagation()}>
        <form className="card-edit" onSubmit={save}>
          <input value={name} autoFocus placeholder="Name" onChange={(e) => setName(e.target.value)} />
          <input
            value={desc}
            placeholder="Description (optional)"
            onChange={(e) => setDesc(e.target.value)}
          />
          {error && <div className="error">{error}</div>}
          <div className="card-edit-actions">
            <button className="primary" disabled={busy || !name.trim()}>
              {busy ? "Saving…" : "Save"}
            </button>
            <button type="button" className="secondary" onClick={() => setEditing(false)}>
              Cancel
            </button>
          </div>
        </form>
      </li>
    );
  }

  return (
    <li className="card" onClick={onOpen}>
      <div className="card-main">
        <div className="card-title">{title}</div>
        {description && <div className="muted small">{description}</div>}
        {subtitle}
      </div>
      <div className="card-actions">
        <button className="secondary" onClick={startEdit}>
          Edit
        </button>
        <button
          className="danger"
          onClick={(e) => {
            e.stopPropagation();
            onDelete();
          }}
        >
          Delete
        </button>
      </div>
    </li>
  );
}
