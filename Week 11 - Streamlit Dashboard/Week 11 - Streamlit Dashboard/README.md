# Week 11: The Streamlit app

**This week your project gains:** a Streamlit web app: register, log in, then look at, search, chart and change your data.

```
CST1510_CW2/
  main.py                 (new) home page: Log in and Register
  pages/                  (new)
    1_Data.py  2_Dashboard.py  3_Manage.py
  app_model/session.py    (new) remembers who is logged in
```

Everything else is last week's code. The pages only call functions from `app_model`; they never write SQL.

---

## Workshop

| Do |
|---|
| **Demo:** run `streamlit run main.py` in `DEMO/project/` and click through every page |
| Topic: `01 - Your First App/` (scripts that rerun) |
| Topic: `02 - Displaying Data and Widgets/` (tables, widgets, filters, charts) |
| Topic: `03 - Wiring In Your Login/` (`session_state`, forms, protected pages, one guard function) |
| Topic: `04 - Layout, Caching and Deployment/` (columns, tabs, the `pages/` folder) |

## Lab

Everything is in `LAB/W11_Lab.ipynb`.

| Part | |
|---|---|
| Steps 1 and 2 | first app, session state and forms |
| Step 3 | register and log in (`session.py`, `main.py`) |
| Step 4 | the Data page (**core ends here**) |
| Steps 5 and 6 | Dashboard and Manage (next stage; finish before Week 12) |

## Folder

| | |
|---|---|
| `DEMO/project/` | the instructor's working example after this week |
| `LAB/` | the step-by-step notebook |
| `0x - topic folders` | walkthrough + examples |
