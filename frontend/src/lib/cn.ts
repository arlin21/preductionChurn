/** Classes utilitaires : concaténation conditionnelle de classes Tailwind. */
export function cn(...classes: Array<string | false | null | undefined>): string {
  return classes.filter(Boolean).join(' ');
}
