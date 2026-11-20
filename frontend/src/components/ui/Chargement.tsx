import { Spinner } from './Spinner';

/** État de chargement centré, avec hauteur configurable. */
export function Chargement({ hauteur = 'h-64' }: { hauteur?: string }) {
  return (
    <div className={`flex ${hauteur} items-center justify-center`}>
      <Spinner size="lg" />
    </div>
  );
}
