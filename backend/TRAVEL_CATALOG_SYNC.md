# AI travel catalog in MongoDB

The Express backend loads the trained catalog from the Python AI service and
stores each source record in the `travelcatalogs` collection. It refreshes the
snapshot after MongoDB connects at backend startup. Chat reads the stored
snapshot; when the collection is empty, it fetches and stores a fresh copy.

Start the Python service first, then run a one-off refresh from `backend`:

```powershell
npm run sync:catalog
```

The sync is safe to repeat. It upserts by catalog type and source ID, preserves
the source ordering, and prunes records from old snapshots only after every
catalog group has been written. Set `TRAVEL_CATALOG_SYNC_ON_START=false` to
disable automatic startup refresh.

The sync includes districts, destinations, attractions, activities, food,
experiences, seasonality, DoTM transportation routes, validated accommodations,
and validated rooms. It does not copy raw source workbooks or scraping files.
