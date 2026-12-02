import React from 'react';
import useBases from '../hooks/useBases';

// Dropdown of known bases, so nobody can mistype a base name
export default function BaseSelect({ value, onChange, disabled, placeholder = 'Select base', exclude }) {
  const bases = useBases();
  return (
    <select value={value} onChange={(e) => onChange(e.target.value)} disabled={disabled} required>
      <option value="">{placeholder}</option>
      {bases.filter((b) => b !== exclude).map((b) => (
        <option key={b} value={b}>{b}</option>
      ))}
    </select>
  );
}
