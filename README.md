# SIBBC Tasks

Department-based task management and review system, built as a standalone Frappe v15 app (`sibbc_tasks`).

- Each **department head** manages their own team: adds members, assigns tasks with due dates, sees a board and a dashboard.
- **Members** get a simple, mobile-friendly portal at **`/tasks`** to see what is due, tick checklists, comment, attach files and submit work.
- **Review system**: heads approve submitted tasks with a 1–5 star rating or send them back with feedback, and run periodic **performance reviews** (stats auto-calculated from tasks) that members acknowledge.
- Login uses normal Frappe user accounts. New members are created as *Website Users* (portal only, no ERP desk access).

## Isolation

This app does not change any other app:

- All DocTypes are prefixed `TM ` (`TM Task`, `TM Department`, …) so they never clash with ERPNext's Task/Department.
- No custom fields, property setters, overrides or `doc_events` on other apps' DocTypes.
- It only adds three roles (`TM Admin`, `TM Department Head`, `TM Member`), one web route (`/tasks`) and its own Desk workspace.
- The only change it makes to existing records is **adding** its own roles to users who are made heads or members.
- `bench --site <site> uninstall-app sibbc_tasks` removes its DocTypes, data and roles.

## Roles

| Role | Can do |
|---|---|
| **TM Admin** (or System Manager) | Create departments and choose heads/deputies, see every department, settings |
| **TM Department Head** | Given automatically to a department's head and deputies. Manage members, tasks, reviews and dashboard for *their* departments only |
| **TM Member** | Given automatically when added to a department. See and work on own tasks, create tasks for themselves (if enabled), read and acknowledge own reviews |

## Task flow

```
Open → In Progress → Submitted for Review → Completed
                         ↓        ↑
                   Changes Requested
```

- Tasks marked *Requires Head Review* must be submitted; the head approves (with rating) or requests changes.
- Tasks without review can be completed directly by the assignee.
- Heads can cancel and reopen. Repeating tasks (daily/weekly/monthly) create their next copy automatically.
- Daily email: due-soon and overdue reminders to each assignee. Weekly email: summary for each head.

## Layout

```
sibbc_tasks/
  hooks.py              hooks (own DocTypes only)
  install.py            roles + default review criteria
  permissions.py        department scoping
  utils.py              shared helpers and stats
  notifications.py      emails / realtime
  scheduler.py          daily + weekly jobs
  api/                  whitelisted endpoints used by the portal
  sibbc_tasks/doctype/  TM DocTypes and controllers (+ tests in tm_task/)
  sibbc_tasks/report/   Desk reports
  www/tasks.html|py     portal entry (built from frontend/)
  public/frontend/      built portal assets (committed)
frontend/               Vue 3 + Vite + Tailwind source for the portal
```

## Deploying to erp.sibbc.org

Run these on the server as the bench user (e.g. `frappe`) from the bench folder (e.g. `~/frappe-bench`).

1. **Check the route is free** (should return 404 before install):
   ```bash
   curl -s -o /dev/null -w "%{http_code}\n" https://erp.sibbc.org/tasks
   ```
2. **Back up first**:
   ```bash
   bench --site erp.sibbc.org backup --with-files
   ```
3. **Get and install the app** (from your private git repo):
   ```bash
   bench get-app https://github.com/williamferdi/sibbc_tasks --branch main
   bench --site erp.sibbc.org install-app sibbc_tasks
   bench build --app sibbc_tasks
   bench restart            # or: sudo supervisorctl restart all
   ```
4. **Set up**: log in as Administrator → give your admin user the **TM Admin** role → open `https://erp.sibbc.org/tasks` → *Departments* → create departments and pick heads. Heads then add members from *Team*.
5. Make sure the site has a working **outgoing email account** (Email Account with *Default Outgoing*), otherwise welcome emails and reminders stay in the queue.

### Updating later

```bash
bench --site erp.sibbc.org backup
cd apps/sibbc_tasks && git pull && cd ../..
bench --site erp.sibbc.org migrate
bench build --app sibbc_tasks
bench restart
```

Do **not** run `bench update` for this — it would also pull and upgrade the other apps.

### Removing

```bash
bench --site erp.sibbc.org uninstall-app sibbc_tasks
bench remove-app sibbc_tasks
```

## Developing the portal

```bash
cd frontend
npm install
VITE_FRAPPE_URL=http://localhost:8000 npm run dev   # proxies API calls to a dev Frappe site
npm run build                                       # writes sibbc_tasks/public/frontend + www/tasks.html
```

Commit the build output so the server never needs Node for this app.

## Tests

On a **test/dev site** (not production):

```bash
bench --site test.localhost set-config allow_tests true
bench --site test.localhost run-tests --app sibbc_tasks
```
