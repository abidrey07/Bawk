BEGIN IMMEDIATE;
CREATE TABLE IF NOT EXISTS ai_reviews(response_id TEXT NOT NULL, problem_id TEXT NOT NULL, review TEXT NOT NULL, supervisor_id TEXT NOT NULL, updated REAL NOT NULL, PRIMARY KEY(response_id,problem_id));
CREATE TABLE IF NOT EXISTS attempts(request_id TEXT PRIMARY KEY, client_id TEXT NOT NULL REFERENCES clients(id), set_id TEXT NOT NULL REFERENCES sets(id), problem_id TEXT NOT NULL, choice_id TEXT NOT NULL, correct INTEGER NOT NULL, created REAL NOT NULL, run_id TEXT REFERENCES practice_runs(id));
CREATE TABLE IF NOT EXISTS chicken_state(client_id TEXT PRIMARY KEY REFERENCES clients(id), level REAL NOT NULL, updated_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS clients(id TEXT PRIMARY KEY, name TEXT NOT NULL, deleted_at REAL, supervisor_id TEXT REFERENCES supervisors(id), first_name TEXT NOT NULL DEFAULT '', last_name TEXT NOT NULL DEFAULT '', date_of_birth TEXT NOT NULL DEFAULT '', caregiver_1 TEXT NOT NULL DEFAULT '', caregiver_2 TEXT NOT NULL DEFAULT '', address TEXT NOT NULL DEFAULT '', ethnicity TEXT NOT NULL DEFAULT '', preferred_spoken_language TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS devices(token_hash TEXT PRIMARY KEY, client_id TEXT NOT NULL REFERENCES clients(id));
CREATE TABLE IF NOT EXISTS goals(id TEXT PRIMARY KEY, client_id TEXT NOT NULL REFERENCES clients(id), title TEXT NOT NULL, deleted_at REAL, description TEXT NOT NULL DEFAULT '', mastery_criteria TEXT NOT NULL DEFAULT '', archived_at REAL);
CREATE TABLE IF NOT EXISTS login_limits(email TEXT PRIMARY KEY, failures INTEGER NOT NULL, blocked_until REAL NOT NULL);
CREATE TABLE IF NOT EXISTS open_attempts(request_id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES practice_runs(id), problem_id TEXT NOT NULL, answer TEXT NOT NULL, review TEXT NOT NULL, created REAL NOT NULL);
CREATE TABLE IF NOT EXISTS pairing(code_hash TEXT PRIMARY KEY, client_id TEXT NOT NULL REFERENCES clients(id), expires REAL NOT NULL);
CREATE TABLE IF NOT EXISTS practice_runs(id TEXT PRIMARY KEY, client_id TEXT NOT NULL REFERENCES clients(id), set_id TEXT NOT NULL REFERENCES sets(id), created REAL NOT NULL, completed REAL);
CREATE TABLE IF NOT EXISTS rbt_assignments(provider_id TEXT NOT NULL REFERENCES rbt_providers(id), client_id TEXT NOT NULL REFERENCES clients(id), PRIMARY KEY(provider_id,client_id));
CREATE TABLE IF NOT EXISTS rbt_devices(token_hash TEXT PRIMARY KEY, provider_id TEXT NOT NULL REFERENCES rbt_providers(id));
CREATE TABLE IF NOT EXISTS rbt_pairing(code_hash TEXT PRIMARY KEY, provider_id TEXT NOT NULL REFERENCES rbt_providers(id), expires REAL NOT NULL);
CREATE TABLE IF NOT EXISTS rbt_providers(id TEXT PRIMARY KEY, supervisor_id TEXT NOT NULL REFERENCES supervisors(id), name TEXT NOT NULL, credentials TEXT NOT NULL, title TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS rbt_sessions(id TEXT PRIMARY KEY, provider_id TEXT NOT NULL REFERENCES rbt_providers(id), client_id TEXT NOT NULL REFERENCES clients(id), request_id TEXT NOT NULL, started_at REAL NOT NULL, ended_at REAL, counts TEXT NOT NULL DEFAULT '[]', fields TEXT NOT NULL DEFAULT '{}', note_text TEXT NOT NULL DEFAULT '', UNIQUE(provider_id,request_id));
CREATE TABLE IF NOT EXISTS responses(id TEXT PRIMARY KEY, client_id TEXT NOT NULL REFERENCES clients(id), set_id TEXT NOT NULL REFERENCES sets(id), answers TEXT NOT NULL, results TEXT NOT NULL, created REAL NOT NULL, run_id TEXT UNIQUE REFERENCES practice_runs(id));
CREATE TABLE IF NOT EXISTS result_overrides(id INTEGER PRIMARY KEY, response_id TEXT NOT NULL, problem_id TEXT NOT NULL, supervisor_id TEXT NOT NULL, previous_result TEXT NOT NULL, result TEXT NOT NULL, created REAL NOT NULL);
CREATE TABLE IF NOT EXISTS seed_rewards(run_id TEXT PRIMARY KEY REFERENCES practice_runs(id), client_id TEXT NOT NULL REFERENCES clients(id), amount INTEGER NOT NULL, attempt INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS sets(id TEXT PRIMARY KEY, client_id TEXT NOT NULL REFERENCES clients(id), goal TEXT NOT NULL, title TEXT NOT NULL, problems TEXT NOT NULL, published INTEGER NOT NULL DEFAULT 0, created REAL NOT NULL, deleted_at REAL, superseded_by TEXT, goal_id TEXT REFERENCES goals(id));
CREATE TABLE IF NOT EXISTS staff_session_notes(
        id TEXT PRIMARY KEY, supervisor_id TEXT NOT NULL REFERENCES supervisors(id),
        client_id TEXT NOT NULL REFERENCES clients(id), request_id TEXT NOT NULL,
        author_role TEXT NOT NULL, provider_name TEXT NOT NULL, started_at REAL NOT NULL,
        ended_at REAL NOT NULL, note_text TEXT NOT NULL, created REAL NOT NULL,
        UNIQUE(supervisor_id,request_id));
CREATE TABLE IF NOT EXISTS supervisor_sessions(token_hash TEXT PRIMARY KEY, supervisor_id TEXT NOT NULL REFERENCES supervisors(id), expires REAL NOT NULL);
CREATE TABLE IF NOT EXISTS supervisors(id TEXT PRIMARY KEY, first_name TEXT NOT NULL, last_name TEXT NOT NULL DEFAULT '', email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, photo TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS video_assets (
        id TEXT PRIMARY KEY, supervisor_id TEXT NOT NULL, client_id TEXT NOT NULL,
        goal_id TEXT NOT NULL, task_id TEXT, status TEXT NOT NULL,
        transcript TEXT NOT NULL, created REAL NOT NULL, updated REAL NOT NULL);
CREATE INDEX IF NOT EXISTS open_attempts_by_run ON open_attempts(run_id,problem_id);
CREATE UNIQUE INDEX IF NOT EXISTS rbt_one_active ON rbt_sessions(provider_id) WHERE ended_at IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS one_active_run ON practice_runs(client_id,set_id) WHERE completed IS NULL;
CREATE INDEX IF NOT EXISTS attempts_by_run ON attempts(run_id,problem_id);
INSERT OR IGNORE INTO bawk_schema(version) VALUES (1);
COMMIT;
