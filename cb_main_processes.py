from sqlalchemy import text
import pandas as pd

def get_word_details(
        word_id,
        engine, 
        table="frenchwords",
    ):

    with engine.connect() as conn:
        sql = f"select * from {table} where fwd_id={word_id}"
        df = pd.read_sql(sql, conn)
        d_selected_word = df.to_dict(orient="records")[0]
        
    return d_selected_word
# ---------------------------------------------
# -- Upload changes to database
def upload(_, englishtext, notes, dword, chk_focus, chk_noncore,
           engine, adminuser=False, table="frenchwords"):

    if not adminuser:
        return

    # ---- define worker function
    def update_field(foreignword, field, value):
        foreignwordq = foreignword.replace("'","''") # Double up singlequotes for SQL

        if type(value) == str:
            valq = value.replace("'","''") if value else ""     # Double up singlequotes for SQL
            sql = f"update {table} set {field}='{valq}' where fwd_word='{foreignwordq}'"
        elif type(value) == bool:
            sql = f"update {table} set {field}={'true' if value else 'false'} where fwd_word='{foreignwordq}'"
        else:
            raise TypeError
        with engine.connect() as conn:
            conn.execute(text(sql))
            conn.commit()
    # --- end of def of update_field

    if (foreignword := dword['fwd_word']):
        if englishtext and englishtext != "<not known>":   # Only upload translation if there is one
            update_field(foreignword, f"fwd_englishword", englishtext)
            dword.update({f"fwd_englishword":englishtext})
        if notes:  # Only upload notes if there are some
            update_field(foreignword, f"fwd_notes", notes)
            dword.update({f"fwd_notes":notes})
        update_field(foreignword, f"fwd_focus", chk_focus)
        update_field(foreignword, f"fwd_noncore", chk_noncore)

    return
    