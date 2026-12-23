// Verbindung zur Supabase-Datenbank. Geteiltes Projekt mit dem Gym-Logbuch; BudgetBuddy nutzt nur Tabellen mit Präfix bb_.
// Beide Werte sind öffentlich gedacht: Die Daten schützt dein Login zusammen mit den Zugriffsregeln (Row Level Security).
// Niemals den Secret key oder service_role-Key hier eintragen.
window.BB_CONFIG = {
  supabaseUrl: 'https://acrascmdypdhriuoqobr.supabase.co',
  supabaseKey: 'sb_publishable_1fejsxZya2nDZ_p7XIZ4uQ_ZJ9BMcBM'
};
