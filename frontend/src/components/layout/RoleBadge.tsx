import { Badge } from '../ui/Badge';
import { ROLE_LABELS } from '../../lib/labels';
import type { Role } from '../../types';

const ROLE_VARIANTS: Record<Role, 'brand' | 'info' | 'success'> = {
  ADMIN: 'brand',
  ANALYST: 'info',
  CLIENT: 'success',
};

/** Étiquette colorée représentant le rôle d'un utilisateur. */
export function RoleBadge({ role }: { role: Role }) {
  return <Badge variant={ROLE_VARIANTS[role]}>{ROLE_LABELS[role]}</Badge>;
}
