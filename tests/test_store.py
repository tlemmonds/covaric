def test_project_crud(clean_db):
    store = clean_db
    assert store.list_projects() == []

    p = store.create_project("Checkout", "e-commerce checkout flows")
    assert p["name"] == "Checkout"
    assert p["model_count"] == 0
    assert store.get_project(p["id"])["description"] == "e-commerce checkout flows"

    updated = store.update_project(p["id"], name="Checkout v2")
    assert updated["name"] == "Checkout v2"

    assert len(store.list_projects()) == 1
    assert store.delete_project(p["id"]) is True
    assert store.get_project(p["id"]) is None
    assert store.delete_project("nonexistent") is False


def test_model_crud_and_workflow_roundtrip(clean_db):
    store = clean_db
    proj = store.create_project("Checkout")
    wf = [
        {"keyword": "When", "text": "the user submits the order"},
        {"keyword": "Then", "text": "the order is confirmed"},
    ]
    m = store.create_model(
        proj["id"],
        name="Payment",
        model_text="OS: Win, Mac\nPay: Card, PayPal\n",
        strength=2,
        workflow=wf,
    )
    assert m["name"] == "Payment"
    assert m["workflow"] == wf  # JSON roundtrip preserved
    assert store.get_project(proj["id"])["model_count"] == 1

    m2 = store.update_model(m["id"], strength=3, workflow=[{"keyword": "Then", "text": "done"}])
    assert m2["strength"] == 3
    assert m2["workflow"] == [{"keyword": "Then", "text": "done"}]
    assert m2["model_text"].startswith("OS:")  # untouched field preserved

    assert [mm["id"] for mm in store.list_models(proj["id"])] == [m["id"]]
    assert store.delete_model(m["id"]) is True
    assert store.list_models(proj["id"]) == []


def test_model_seeds_roundtrip(clean_db):
    store = clean_db
    proj = store.create_project("Checkout")
    seeds = [{"OS": "Win", "Pay": "Card"}, {"Pay": "PayPal"}]
    m = store.create_model(proj["id"], name="Payment", model_text="OS: Win, Mac\n", seeds=seeds)
    assert m["seeds"] == seeds  # JSON roundtrip preserved
    # Default is an empty list when omitted.
    m2 = store.create_model(proj["id"], name="NoSeeds")
    assert m2["seeds"] == []
    # Update replaces, and leaves other fields untouched.
    m3 = store.update_model(m["id"], seeds=[{"OS": "Mac"}])
    assert m3["seeds"] == [{"OS": "Mac"}]
    assert m3["name"] == "Payment"


def test_create_model_requires_existing_project(clean_db):
    store = clean_db
    assert store.create_model("ghost", name="X") is None


def test_deleting_project_cascades_models(clean_db):
    store = clean_db
    proj = store.create_project("P")
    m = store.create_model(proj["id"], name="M")
    assert store.get_model(m["id"]) is not None
    store.delete_project(proj["id"])
    assert store.get_model(m["id"]) is None  # cascaded
