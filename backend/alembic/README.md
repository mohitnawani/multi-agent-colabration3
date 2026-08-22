# Database migrations

Run these commands from `backend`:

```sh
alembic upgrade head
```

Create a migration after changing `app/models/orm_models.py`:

```sh
alembic revision --autogenerate -m "describe the schema change"
alembic upgrade head
```

For a database that was previously created by `Base.metadata.create_all()`, verify
that its schema matches the initial migration and run this once before deploying
the migration-enabled application:

```sh
alembic stamp 20260821_0001
```

`stamp` records the existing schema without executing the initial `CREATE TABLE`
migration; it must not be used for a new or mismatched database.
