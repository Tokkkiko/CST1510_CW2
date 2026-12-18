"""
ai.py - Week 12: ask an AI model questions about your own data.

Groq (free tier) and OpenAI both use the `openai` library, so the code is the same.
Only the settings below change.
"""

from openai import OpenAI, OpenAIError

# ---- Settings ------------------------------------------------------------------
AI_PROVIDER = "groq"            # "groq" or "openai"
AI_SETTINGS = {
    "groq":   {"base_url": "https://api.groq.com/openai/v1", "model": "openai/gpt-oss-120b"},
    "openai": {"base_url": None,                              "model": "gpt-4o-mini"},
}
# Model names change over time. If you get a "model not found" error, look at the
# provider's current model list and paste a current name into "model" above.

#I decided to change my AI so it could answer the place with the highest magnitude earthquake
SYSTEM_PROMPT = (
    'You are a careful data assistant inside a small app. You are given a summary '
    'of the dataset: statistics, the highest and lowest rows for each numeric column, '
    'category counts and sample rows. Answer using only that information. If it does '
    'not contain the answer (for example a question about a row that is not listed), '
    'say what is missing instead of guessing. Keep answers short.'
)


#def build_data_summary(df, sample_rows=5):
 #   """Turn a DataFrame into a short piece of text the AI can read.

  #  We send a SUMMARY, not the whole table: it is cheaper and faster,
   # and it keeps the rest of your data private.
    #"""
    #lines = [f"The dataset has {len(df)} rows and these columns: {', '.join(df.columns)}."]

   # numbers = df.select_dtypes("number").drop(columns=["row_id"], errors="ignore")
   # if not numbers.empty:
    #    lines.append("Numeric columns (count, mean, min, max):")
     #   lines.append(numbers.describe().loc[["count", "mean", "min", "max"]].round(2).to_string())

   # for column in df.select_dtypes(exclude="number").columns:
    #    if 1 < df[column].nunique() <= 20:                       # a short list of categories
     #       counts = df[column].value_counts().head(10)
      #      lines.append(f"Rows per {column}: " + ", ".join(f"{k}: {v}" for k, v in counts.items()))

  #  lines.append(f"First {sample_rows} rows:")
  #  lines.append(df.head(sample_rows).to_string(index=False))
  #  return "\n".join(lines)

def build_data_summary(df, sample_rows=5, top_n=5, max_full_rows=60):
    """Turn a DataFrame into text the AI can read."""
    lines = [f'The dataset has {len(df)} rows and these columns: {", ".join(df.columns)}.']

    # 1. Small table: just send every row, nothing can be missed.
    if len(df) <= max_full_rows:
        lines.append('All rows:')
        lines.append(df.to_string(index=False))
        return '\n'.join(lines)

    skip = {'row_id', 'latitude', 'longitude'}          # extremes of these are meaningless
    numbers = df.select_dtypes('number').drop(columns=list(skip), errors='ignore')

    # 2. Statistics for number columns (as before)
    if not numbers.empty:
        lines.append('Numeric columns (count, mean, min, max):')
        lines.append(numbers.describe().loc[['count', 'mean', 'min', 'max']].round(2).to_string())

    # 3. NEW: the actual rows at the top and bottom of every number column
    for column in numbers.columns:
        lines.append(f'Top {top_n} rows by {column} (highest first):')
        lines.append(df.nlargest(top_n, column).to_string(index=False))
        lines.append(f'Bottom {top_n} rows by {column} (lowest first):')
        lines.append(df.nsmallest(top_n, column).to_string(index=False))

    # 4. Counts for text columns: short category lists in full, long ones as a top-10
    for column in df.select_dtypes(exclude='number').columns:
        unique = df[column].nunique()
        if column == 'time' or unique <= 1:
            continue
        counts = df[column].value_counts().head(10)
        label = 'Rows per' if unique <= 20 else 'Most common'
        lines.append(f'{label} {column}: ' + ', '.join(f'{k}: {v}' for k, v in counts.items()))

    lines.append(f'First {sample_rows} rows:')
    lines.append(df.head(sample_rows).to_string(index=False))
    return '\n'.join(lines)

def make_client(api_key):
    """Create the AI client for the provider chosen above."""
    settings = AI_SETTINGS[AI_PROVIDER]
    return OpenAI(api_key=api_key, base_url=settings["base_url"])


def ask_ai(question, df, api_key=None, history=None, client=None):
    """Ask one question about the data. Returns the answer as text.

    history: the earlier chat, a list of {"role": ..., "content": ...} dictionaries.
    client:  can be passed in for testing, so no real network call is made.
    """
    if client is None:
        if not api_key:
            return "No API key found. See the Ask AI page for how to add one."
        client = make_client(api_key)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "system", "content": build_data_summary(df)},
    ]
    messages += history or []
    messages.append({"role": "user", "content": question})

    try:
        response = client.chat.completions.create(
            model=AI_SETTINGS[AI_PROVIDER]["model"],
            messages=messages,
            temperature=0.2,
        )
    except OpenAIError as error:
        return f"The AI service returned an error: {error}"
    return response.choices[0].message.content
