"""Chaves do modelo de dados: fonte única para o banco SQLite e para os testes."""

PRIMARY_KEYS = {
    "products": ["product_id"],
    "sales_reps": ["rep_id"],
    "campaigns": ["campaign_id"],
    "leads": ["lead_id"],
    "accounts": ["account_id"],
    "contacts": ["contact_id"],
    "opportunities": ["opportunity_id"],
    # cada oportunidade passa uma vez por etapa
    "opportunity_stage_history": ["opportunity_id", "stage"],
    "opportunity_line_items": ["line_item_id"],
    "subscriptions": ["subscription_id"],
    "invoices": ["invoice_id"],
    "tickets": ["ticket_id"],
    "reviews": ["review_id"],
}

# (tabela filha, coluna, tabela mãe, chave)
FOREIGN_KEYS = [
    ("leads", "campaign_id", "campaigns", "campaign_id"),
    ("leads", "owner_rep_id", "sales_reps", "rep_id"),
    ("accounts", "source_lead_id", "leads", "lead_id"),
    ("accounts", "owner_rep_id", "sales_reps", "rep_id"),
    ("contacts", "account_id", "accounts", "account_id"),
    ("opportunities", "account_id", "accounts", "account_id"),
    ("opportunities", "rep_id", "sales_reps", "rep_id"),
    ("opportunity_stage_history", "opportunity_id", "opportunities", "opportunity_id"),
    ("opportunity_line_items", "opportunity_id", "opportunities", "opportunity_id"),
    ("opportunity_line_items", "product_id", "products", "product_id"),
    ("subscriptions", "account_id", "accounts", "account_id"),
    ("subscriptions", "product_id", "products", "product_id"),
    ("subscriptions", "opportunity_id", "opportunities", "opportunity_id"),
    ("invoices", "account_id", "accounts", "account_id"),
    ("tickets", "account_id", "accounts", "account_id"),
    ("reviews", "account_id", "accounts", "account_id"),
]
