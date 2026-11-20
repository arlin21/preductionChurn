import { useState, type FormEvent } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Card, CardContent } from '../components/ui/Card';
import { Input } from '../components/ui/Input';
import { Button } from '../components/ui/Button';
import { Alert } from '../components/ui/Alert';
import { messageErreur } from '../lib/api';

interface EtatRedirection {
  depuis?: string;
}

/** Page de connexion (formulaire email / mot de passe). */
export function Connexion() {
  const { connexion, utilisateur } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState('');
  const [motDePasse, setMotDePasse] = useState('');
  const [erreur, setErreur] = useState<string | null>(null);
  const [enCours, setEnCours] = useState(false);

  const destination = (location.state as EtatRedirection | null)?.depuis ?? '/tableau-de-bord';

  // Déjà connecté : on redirige immédiatement.
  if (utilisateur) {
    navigate(destination, { replace: true });
  }

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setErreur(null);
    setEnCours(true);
    try {
      await connexion(email.trim(), motDePasse);
      navigate(destination, { replace: true });
    } catch (error: unknown) {
      setErreur(messageErreur(error));
    } finally {
      setEnCours(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-100 p-4">
      <div className="w-full max-w-md space-y-4">
        <div className="text-center">
          <span className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-brand-600 text-lg font-bold text-white">
            Ch
          </span>
          <h1 className="text-xl font-semibold text-slate-800">
            Prédiction du désabonnement client
          </h1>
          <p className="text-sm text-slate-500">
            Connectez-vous pour accéder à votre espace.
          </p>
        </div>

        <Card>
          <CardContent>
            <form onSubmit={onSubmit} className="space-y-4">
              {erreur && <Alert variant="error" title="Connexion impossible">{erreur}</Alert>}

              <Input
                label="Adresse e-mail"
                name="email"
                type="email"
                autoComplete="username"
                required
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="vous@exemple.fr"
              />
              <Input
                label="Mot de passe"
                name="password"
                type="password"
                autoComplete="current-password"
                required
                value={motDePasse}
                onChange={(event) => setMotDePasse(event.target.value)}
                placeholder="••••••••"
              />

              <Button type="submit" loading={enCours} className="w-full">
                Se connecter
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card className="bg-slate-50">
          <CardContent className="text-sm text-slate-600">
            <p className="mb-2 font-semibold text-slate-700">Comptes de démonstration</p>
            <ul className="space-y-1">
              <li>
                Administrateur : <code className="text-slate-800">admin@churn-demo.fr</code>
              </li>
              <li>
                Analyste : <code className="text-slate-800">analyste@churn-demo.fr</code>
              </li>
              <li>
                Client : <code className="text-slate-800">client@churn-demo.fr</code>
              </li>
            </ul>
            <p className="mt-2">
              Mot de passe commun : <code className="text-slate-800">Demo1234!</code>
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
