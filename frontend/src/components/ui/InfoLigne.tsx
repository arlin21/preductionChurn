/** Paire libellé / valeur utilisée dans les fiches de détail. */
export function InfoLigne({ label, valeur }: { label: string; valeur: string }) {
  return (
    <div>
      <dt className="text-xs uppercase tracking-wide text-slate-400">{label}</dt>
      <dd className="text-slate-700">{valeur}</dd>
    </div>
  );
}
