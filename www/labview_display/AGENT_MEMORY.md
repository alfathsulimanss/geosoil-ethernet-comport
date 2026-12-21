# Agent Memory

## Architecture & Progress
- `labview_display/main.py`: Tkinter + Matplotlib GUI (`DataDisplayApp`) that loads stage data from MySQL via `DatabaseHandler.get_stage_data(fileid, stage_name)`, displays it in a `ttk.Treeview` (`Data Table` tab), and plots it in `refresh_graph()` (`Graph` tab) as well as consolidation tabs (`T50`, `T90`, `T100`).
- `labview_display/database_handler.py`: MySQL data access layer (`DatabaseHandler`).

## Recent Changes
- Updated `DatabaseHandler.get_stage_data` in `labview_display/database_handler.py` to order `historydata` rows by `` `timestamp` ASC `` (falling back to `` `elapsetime` ASC `` only if `timestamp` is absent from `actual_columns`), so both the `Data Table` and `Graph` tabs display and plot records in `timestamp` order.
- Removed `.sort_values('Minutes')` from `_prepare_consolidation_work`, `_calculate_t90`, `_calculate_t100`, and `_draw_t100_plot` in `labview_display/main.py` so T50/T90/T100 calculations and plots preserve the `timestamp` order from `get_stage_data`.
- Fixed `Details` tab mapping in `labview_display/geologicdataeditor.py` (`build_details_tab`, `save_data`) to match actual `testfile` columns (`jobno`, `jobdesc`, `specimentno`, and `depth`/`height`/`diameter`/`weight` formatted as `Depth/Height/Diameter/Weight`) and display `TEST TYPE` from `historydata.testtype` via `TEST_TYPE_NAMES`, removing the positional `table_columns[idx]` fallback that caused shifted values.

## Decisions
- T50/T90/T100 calculations and plots now preserve the `timestamp` order returned by `get_stage_data` instead of re-sorting by `elapsetime` (`Minutes`).

## Next Steps
- Verify against a live stage dataset in the UI if needed (note: if `timestamp` is stored as a `TIME` column without a date and spans midnight, `ORDER BY timestamp ASC` will sort `00:xx:xx` before `20:xx:xx`).
