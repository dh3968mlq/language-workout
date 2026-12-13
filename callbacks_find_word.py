'''
Callbacks for the find word modal
PARENT OF:
    none
CHILD OF:
    main screen (root)
    vocab lists (vl)
'''
from dash import Input, Output, State, ctx, clientside_callback
import utils

def cre_callbacks(app, engine, prefix, lspec, adminuser=False):
    language=lspec["language"]
    colheading = lspec["colheading"]

    outputs = [
        ("fw-aggrid-find","rowData"), ("fw-btn-select", "disabled"), 
        ("fw-find-text", "value"), ("fw-modal", "opened"),
        ("fw-segmented-lang", "value"), ("fw-segmented-within", "value"),
        ("fw-text-wordcount", "children"), ("fw-store-context","data"), 
        ("fw-store-results-for-root","data"), # -- returning results to main screen
        ("fw-store-results-for-vl","data"), # -- returning results to vocab lists screen
        ("vl-modal", "opened"),  # Parent update: ugly to do this from here, but maybe alternatives are uglier
    ]
    inputs = [
        ("root-fw-button-search","n_clicks"), # -- On parent screen, part of the fw functional group
        ("vl-fw-btn-add-word","n_clicks"), # -- PARENT trigger, ditto
        ('fw-aggrid-find', 'cellDoubleClicked'), ("fw-aggrid-find","selectedRows"), 
        ("fw-btn-cancel","n_clicks"), ("fw-btn-select","n_clicks"),
        ("fw-find-text","value"), ("fw-modal", "opened"),
        ("fw-segmented-lang", "value"), ("fw-segmented-within", "value")
    ]
    states = [
        ("fw-store-context","data"), ("root-store-selected-word", "data"),
    ]

    callback_outputs = (Output(prefix+elid, elprop, allow_duplicate=True) for (elid, elprop) in outputs)
    callback_inputs = (Input(prefix+elid,elprop) for (elid, elprop) in inputs)
    callback_states = (State(prefix+elid,elprop) for (elid, elprop) in states)

    @app.callback(*callback_outputs, *callback_inputs, *callback_states, prevent_initial_call=True)
    def find_word_callback(*args):
        dp, dr = utils.cb_collate(args, ltrim = len(prefix))
        trigger = ctx.triggered_id
        fulltrigger = ctx.triggered[0]["prop_id"]

        if fw_opened := (trigger == prefix+"root-fw-button-search"):  # Opened from main screen
            dr["fw-modal.opened"] = True
            dr["fw-store-context.data"] = "base"
            dr["fw-find-text.value"] = dp["root-store-selected-word.data"]["fwd_word"]
            dr["fw-segmented-within.value"] = "within"
            dr["fw-segmented-lang.value"] = language.title()

            dp["fw-find-text.value"] = dr["fw-find-text.value"]  # needed later

        elif fw_opened := (trigger == prefix+"vl-fw-btn-add-word"):  # Opened from vocab list screen
            dr["fw-modal.opened"] = True
            dr["fw-store-context.data"] = "vocablists"
            dr["vl-modal.opened"] = False  # Ugly, but no obvious better alternative

        elif fulltrigger in [prefix+"fw-btn-select.n_clicks", prefix+"fw-aggrid-find.cellDoubleClicked"]:
            context = dp["fw-store-context.data"]
            if dp["fw-aggrid-find.selectedRows"]:
                row = dp['fw-aggrid-find.selectedRows'][0]
                if context == "base":
                    dr["fw-modal.opened"] = False
                    # -- return data to main screen
                    dr["fw-store-results-for-root.data"] = {
                        "fwd_id":row["id"]
                    }
                elif context == "vocablists":
                    dr["fw-modal.opened"] = False
                    dr["fw-store-results-for-vl.data"] = {
                        "row":row
                    }
                else:
                    raise ValueError(f"Unknown context: {context}")

        elif trigger == prefix+"fw-btn-cancel" or (trigger == prefix+"fw-modal" and dp["fw-modal.opened"] == False):
            dr["fw-modal.opened"] = False
            if dp["fw-store-context.data"] == "vocablists":
                dr["fw-store-results-for-vl.data"] = {}  # Triggers reopening of vocab list screen

        # -- populate the table either on window open or user triggers
        if fw_opened or trigger in [prefix+"fw-find-text", prefix+"fw-segmented-within", prefix+"fw-segmented-lang"]:
            dr["fw-aggrid-find.rowData"], \
                dr["fw-text-wordcount.children"] = utils.cre_find_table_data(
                searchstr=dp["fw-find-text.value"],
                engine=engine,
                language=language,
                colheading=colheading,
                searchwithin=(dp["fw-segmented-within.value"] == "within"), 
                searchenglish=(dp["fw-segmented-lang.value"] == "English")
            )

        # -- disable select button if no row selected
        dr["fw-btn-select.disabled"] = (not dp["fw-aggrid-find.selectedRows"])

        return utils.cb_results(dr, prefix=prefix)

# ----------------------------------------------------------------    
# -- There appears no way to set the focus or select text using a normal callback
# -- When modal is opened, set focus to the textinput and select all text
    clientside_callback(
        f"""
        async function(opened) {{
            if (opened) {{
                // Delay 100ms, seems necessary
                await new Promise(r => setTimeout(r, 100));
                let inputid = document.getElementById("{prefix}fw-find-text");
                inputid.focus({{ focusVisible: true }});
                inputid.select();
            }}
            return;
        }}
        """,
        Input(prefix+"fw-modal", "opened"),
    )

