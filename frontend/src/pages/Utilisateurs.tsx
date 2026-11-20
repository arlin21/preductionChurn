import { useState, type FormEvent } from 'react';
import { api, messageErreur } from '../lib/api';
import { useAsync } from '../hooks/useAsync';
import { useAuth } from '../context/AuthContext';
import { Alert } from '../components/ui/Alert';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card';
import { Chargement } from '../components/ui/Chargement';
import { Dialog } from '../components/ui/Dialog';
import { EmptyState } from '../components/ui/EmptyState';
import { Input } from '../components/ui/Input';
import { Pagination } from '../components/ui/Pagination';
import { Select } from '../components/ui/Select';
import { StatCard } from '../components/ui/StatCard';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeaderCell,
  TableRow,
} from '../components/ui/Table';
import { ROLE_LABELS, label } from '../lib/labels';
import { formatDateHeure, formatEntier } from '../lib/format';
import type { Role, User } from '../types';

const OPTIONS_ROLE = [
  { value: 'ADMIN', label: 'Administrateur' },
  { value: 'ANALYST', label: 'Analyste' },
  { value: 'CLIENT', label: 'Client' },
];

/** Gestion des comptes utilisateurs (réservée aux administrateurs). */
export function Utilisateurs() {
  const { utilisateur } = useAuth();
  const [page, setPage] = useState(1);
  const [filtreRole, setFiltreRole] = useState('');
  const [recherche, setRecherche] = useState('');

  const utilisateursAsync = useAsync(
    () =>
      api.listUsers({
        page,
        page_size: 20,
        role: filtreRole === '' ? '' : (filtreRole as Role),
        search: recherche.trim() || undefined,
      }),
    [page, filtreRole, recherche],
  );
  const statsAsync = useAsync(() => api.userStats(), []);

  const [creationOuverte, setCreationOuverte] = useState(false);
  const [edition, setEdition] = useState<User | null>(null);
  const [erreurAction, setErreurAction] = useState<string | null>(null);

  const recharger = () => {
    utilisateursAsync.recharger();
    statsAsync.recharger();
  };

  const supprimer = async (utilisateurCible: User) => {
    if (utilisateurCible.id === utilisateur?.id) {
      setErreurAction('Vous ne pouvez pas supprimer votre propre compte.');
      return;
    }
    if (!window.confirm(`Supprimer le compte de « ${utilisateurCible.full_name} » ?`)) {
      return;
    }
    setErreurAction(null);
    try {
      await api.deleteUser(utilisateurCible.id);
      recharger();
    } catch (error: unknown) {
      setErreurAction(messageErreur(error));
    }
  };

  const stats = statsAsync.donnees;

  return (
    <div className="space-y-6">
      {erreurAction && <Alert variant="error">{erreurAction}</Alert>}

      {stats && (
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
          <StatCard label="Utilisateurs" valeur={formatEntier(stats.total_users)} accent="indigo" />
          <StatCard label="Comptes actifs" valeur={formatEntier(stats.active_users)} accent="vert" />
          <StatCard label="Administrateurs" valeur={formatEntier(stats.ADMIN)} />
          <StatCard label="Analystes" valeur={formatEntier(stats.ANALYST)} />
          <StatCard label="Clients" valeur={formatEntier(stats.CLIENT)} />
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Comptes utilisateurs</CardTitle>
          <Button size="sm" onClick={() => setCreationOuverte(true)}>
            Nouveau compte
          </Button>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-2">
            <Select
              label="Rôle"
              name="filtreRole"
              placeholder="Tous les rôles"
              options={OPTIONS_ROLE}
              value={filtreRole}
              onChange={(event) => {
                setFiltreRole(event.target.value);
                setPage(1);
              }}
            />
            <Input
              label="Recherche (nom ou e-mail)"
              name="recherche"
              value={recherche}
              placeholder="Ex. : analyste@churn-demo.fr"
              onChange={(event) => {
                setRecherche(event.target.value);
                setPage(1);
              }}
            />
          </div>

          {utilisateursAsync.chargement && <Chargement />}
          {utilisateursAsync.erreur && (
            <Alert variant="error" title="Chargement impossible">
              {utilisateursAsync.erreur}
            </Alert>
          )}
          {!utilisateursAsync.chargement &&
            !utilisateursAsync.erreur &&
            utilisateursAsync.donnees?.items.length === 0 && (
              <EmptyState
                titre="Aucun utilisateur"
                description="Aucun compte ne correspond aux filtres sélectionnés."
              />
            )}

          {utilisateursAsync.donnees && utilisateursAsync.donnees.items.length > 0 && (
            <>
              <Table>
                <TableHead>
                  <TableRow>
                    <TableHeaderCell>Nom</TableHeaderCell>
                    <TableHeaderCell>E-mail</TableHeaderCell>
                    <TableHeaderCell>Rôle</TableHeaderCell>
                    <TableHeaderCell>Actif</TableHeaderCell>
                    <TableHeaderCell>Créé le</TableHeaderCell>
                    <TableHeaderCell>Actions</TableHeaderCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {utilisateursAsync.donnees.items.map((compte) => (
                    <TableRow key={compte.id}>
                      <TableCell className="font-medium text-slate-800">
                        {compte.full_name}
                        {compte.id === utilisateur?.id && (
                          <span className="ml-2 text-xs text-slate-400">(vous)</span>
                        )}
                      </TableCell>
                      <TableCell>{compte.email}</TableCell>
                      <TableCell>
                        <Badge variant="brand">{label(ROLE_LABELS, compte.role)}</Badge>
                      </TableCell>
                      <TableCell>
                        <Badge variant={compte.is_active ? 'success' : 'neutral'}>
                          {compte.is_active ? 'Oui' : 'Non'}
                        </Badge>
                      </TableCell>
                      <TableCell>{formatDateHeure(compte.created_at)}</TableCell>
                      <TableCell>
                        <div className="flex gap-2">
                          <Button size="sm" variant="outline" onClick={() => setEdition(compte)}>
                            Modifier
                          </Button>
                          <Button size="sm" variant="danger" onClick={() => supprimer(compte)}>
                            Supprimer
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
              <Pagination meta={utilisateursAsync.donnees.meta} onChange={setPage} />
            </>
          )}
        </CardContent>
      </Card>

      <Dialog open={creationOuverte} onClose={() => setCreationOuverte(false)} title="Nouveau compte">
        <FormulaireUtilisateur
          onAnnule={() => setCreationOuverte(false)}
          onTermine={() => {
            setCreationOuverte(false);
            recharger();
          }}
        />
      </Dialog>

      <Dialog
        open={edition !== null}
        onClose={() => setEdition(null)}
        title={edition ? `Modifier « ${edition.full_name} »` : 'Modifier le compte'}
      >
        {edition && (
          <FormulaireUtilisateur
            utilisateur={edition}
            onAnnule={() => setEdition(null)}
            onTermine={() => {
              setEdition(null);
              recharger();
            }}
          />
        )}
      </Dialog>
    </div>
  );
}

function FormulaireUtilisateur({
  utilisateur,
  onAnnule,
  onTermine,
}: {
  utilisateur?: User;
  onAnnule: () => void;
  onTermine: () => void;
}) {
  const modeEdition = utilisateur !== undefined;
  const [nomComplet, setNomComplet] = useState(utilisateur?.full_name ?? '');
  const [email, setEmail] = useState(utilisateur?.email ?? '');
  const [role, setRole] = useState<Role>(utilisateur?.role ?? 'CLIENT');
  const [actif, setActif] = useState(utilisateur?.is_active ?? true);
  const [motDePasse, setMotDePasse] = useState('');
  const [envoi, setEnvoi] = useState(false);
  const [erreur, setErreur] = useState<string | null>(null);

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setErreur(null);

    if (nomComplet.trim().length < 2) {
      setErreur('Le nom complet doit comporter au moins 2 caractères.');
      return;
    }
    if (!modeEdition && motDePasse.length < 8) {
      setErreur('Le mot de passe doit comporter au moins 8 caractères.');
      return;
    }
    if (modeEdition && motDePasse.length > 0 && motDePasse.length < 8) {
      setErreur('Le nouveau mot de passe doit comporter au moins 8 caractères.');
      return;
    }

    setEnvoi(true);
    try {
      if (modeEdition && utilisateur) {
        await api.updateUser(utilisateur.id, {
          full_name: nomComplet.trim(),
          email: email.trim(),
          role,
          is_active: actif,
          ...(motDePasse ? { password: motDePasse } : {}),
        });
      } else {
        await api.createUser({
          full_name: nomComplet.trim(),
          email: email.trim(),
          role,
          is_active: actif,
          password: motDePasse,
        });
      }
      onTermine();
    } catch (error: unknown) {
      setErreur(messageErreur(error));
    } finally {
      setEnvoi(false);
    }
  };

  return (
    <form onSubmit={onSubmit} className="space-y-4">
      {erreur && <Alert variant="error" title="Enregistrement impossible">{erreur}</Alert>}

      <Input
        label="Nom complet"
        name="full_name"
        value={nomComplet}
        onChange={(event) => setNomComplet(event.target.value)}
        required
      />
      <Input
        label="Adresse e-mail"
        name="email"
        type="email"
        value={email}
        onChange={(event) => setEmail(event.target.value)}
        required
      />
      <Select
        label="Rôle"
        name="role"
        options={OPTIONS_ROLE}
        value={role}
        onChange={(event) => setRole(event.target.value as Role)}
      />
      <Input
        label={modeEdition ? 'Nouveau mot de passe (facultatif)' : 'Mot de passe'}
        name="password"
        type="password"
        autoComplete="new-password"
        value={motDePasse}
        onChange={(event) => setMotDePasse(event.target.value)}
        aide={modeEdition ? 'Laisser vide pour conserver le mot de passe actuel.' : 'Au moins 8 caractères.'}
        required={!modeEdition}
      />
      <label className="flex items-center gap-2 text-sm text-slate-600">
        <input
          type="checkbox"
          checked={actif}
          onChange={(event) => setActif(event.target.checked)}
          className="h-4 w-4 rounded border-slate-300"
        />
        Compte actif
      </label>

      <div className="flex justify-end gap-2">
        <Button type="button" variant="outline" onClick={onAnnule}>
          Annuler
        </Button>
        <Button type="submit" loading={envoi} disabled={envoi}>
          {modeEdition ? 'Enregistrer' : 'Créer le compte'}
        </Button>
      </div>
    </form>
  );
}
