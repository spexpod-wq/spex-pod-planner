from spex_pod_planner.catalog import load_catalog


def test_catalog_loads_five_models():
    catalog = load_catalog()
    assert len(catalog.models) == 5
    assert catalog.get("spex-one-max").seats == 1
    assert catalog.get("spex-six-max").footprint_m2 == round(2.726 * 2.726, 10)


def test_recommend_for_three_people():
    catalog = load_catalog()
    recs = catalog.recommend(3)
    assert recs[0].id == "spex-four-max"
    assert all(m.seats >= 3 for m in recs)


def test_fits_in_room():
    model = load_catalog().get("spex-one-max")
    assert model.fits_in_room(2000, 2000)
    assert not model.fits_in_room(900, 900)
