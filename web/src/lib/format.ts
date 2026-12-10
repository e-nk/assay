const dayMonth = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" });
const dayMonthYear = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric" });

/** "3 Dec", or "3 Dec 2025" when the date is not in the current year. */
export function formatShortDate(iso: string, now: Date = new Date()): string {
  const date = new Date(iso);
  return date.getFullYear() === now.getFullYear() ? dayMonth.format(date) : dayMonthYear.format(date);
}

const time = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit" });

/** "08:12 today", or "3 Dec" on any other day. */
export function formatDayOrTime(iso: string, now: Date = new Date()): string {
  const date = new Date(iso);
  return date.toDateString() === now.toDateString() ? `${time.format(date)} today` : formatShortDate(iso, now);
}

const words =["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten"];

/** "Four", "Twelve" stays "12": a count to start a sentence with. */
export function countWord(n: number): string {
  return words[n] ?? String(n);
}

/** "4 Dec, 14:20", with the year when it is not the current year. */
export function formatDateTime(iso: string, now: Date = new Date()): string {
  return `${formatShortDate(iso, now)}, ${time.format(new Date(iso))}`;
}
