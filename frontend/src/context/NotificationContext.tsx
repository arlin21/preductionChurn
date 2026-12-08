import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import { cn } from '../lib/cn';

export type NotificationVariant = 'success' | 'info' | 'warning' | 'error';

export interface Notification {
  id: number;
  message: string;
  titre?: string;
  variant: NotificationVariant;
}

interface OptionsNotification {
  variant?: NotificationVariant;
  titre?: string;
  /** Durée d'affichage en millisecondes (5000 par défaut). */
  duree?: number;
}

interface NotificationContextValue {
  notifications: Notification[];
  notifier: (message: string, options?: OptionsNotification) => void;
  fermer: (id: number) => void;
}

const NotificationContext = createContext<NotificationContextValue | null>(null);

const VARIANT_CLASSES: Record<NotificationVariant, string> = {
  success: 'border-emerald-200 bg-emerald-50 text-emerald-800',
  info: 'border-sky-200 bg-sky-50 text-sky-800',
  warning: 'border-amber-200 bg-amber-50 text-amber-800',
  error: 'border-red-200 bg-red-50 text-red-800',
};

const VARIANT_ICONES: Record<NotificationVariant, string> = {
  success: '✓',
  info: 'i',
  warning: '!',
  error: '×',
};

/**
 * Fournit un système de notifications (toasts) à toute l'application.
 * Chaque retour (envoi de message, export, prédiction…) peut déclencher un toast.
 */
export function NotificationProvider({ children }: { children: ReactNode }) {
  const [notifications, setNotifications] = useState<Notification[]>([]);

  const fermer = useCallback((id: number) => {
    setNotifications((precedent) => precedent.filter((item) => item.id !== id));
  }, []);

  const notifier = useCallback(
    (message: string, options: OptionsNotification = {}) => {
      const id = Date.now() + Math.random();
      setNotifications((precedent) => [
        ...precedent,
        { id, message, titre: options.titre, variant: options.variant ?? 'info' },
      ]);
      const duree = options.duree ?? 5000;
      window.setTimeout(() => {
        setNotifications((precedent) => precedent.filter((item) => item.id !== id));
      }, duree);
    },
    [],
  );

  const valeur = useMemo(
    () => ({ notifications, notifier, fermer }),
    [notifications, notifier, fermer],
  );

  return (
    <NotificationContext.Provider value={valeur}>
      {children}
      <div
        aria-live="polite"
        className="pointer-events-none fixed right-4 top-4 z-[100] flex w-80 max-w-[calc(100vw-2rem)] flex-col gap-2"
      >
        {notifications.map((notification) => (
          <div
            key={notification.id}
            role="status"
            className={cn(
              'pointer-events-auto flex items-start gap-3 rounded-lg border px-4 py-3 shadow-lg',
              VARIANT_CLASSES[notification.variant],
            )}
          >
            <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-white/70 text-xs font-bold">
              {VARIANT_ICONES[notification.variant]}
            </span>
            <div className="min-w-0 flex-1">
              {notification.titre && <p className="font-semibold">{notification.titre}</p>}
              <p className="text-sm">{notification.message}</p>
            </div>
            <button
              type="button"
              aria-label="Fermer la notification"
              onClick={() => fermer(notification.id)}
              className="shrink-0 rounded p-0.5 text-current/70 hover:bg-white/60"
            >
              <svg viewBox="0 0 20 20" fill="currentColor" className="h-4 w-4">
                <path d="M6.28 5.22a.75.75 0 0 0-1.06 1.06L8.94 10l-3.72 3.72a.75.75 0 1 0 1.06 1.06L10 11.06l3.72 3.72a.75.75 0 1 0 1.06-1.06L11.06 10l3.72-3.72a.75.75 0 0 0-1.06-1.06L10 8.94 6.28 5.22Z" />
              </svg>
            </button>
          </div>
        ))}
      </div>
    </NotificationContext.Provider>
  );
}

/** Accès au système de notifications depuis un composant. */
export function useNotification(): NotificationContextValue {
  const contexte = useContext(NotificationContext);
  if (!contexte) {
    throw new Error("useNotification doit être utilisé dans un NotificationProvider.");
  }
  return contexte;
}
