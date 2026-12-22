"""Tests for ref/refs layer kinds, names, polities, memberships and districts."""

import pytest

from saskan_grid.domain.models import (
    ALWAYS,
    NONE,
    Aggregate,
    Boundary,
    Category,
    Dataset,
    District,
    Extent,
    GridSpec,
    LayerDef,
    Membership,
    NameRecord,
    Polity,
    PolityCatalog,
    PolityLevel,
    Unit,
    Validity,
    ValueKind,
    check_names,
)

POLITY = LayerDef(
    "polity", Category.POLITICAL, ValueKind.REF, Aggregate.MODE, catalog="polities"
)
CLAIMS = LayerDef(
    "claims", Category.POLITICAL, ValueKind.REFS, Aggregate.UNION, catalog="polities"
)


def names(*tags: str) -> tuple[NameRecord, ...]:
    """One always-valid name record per tag."""
    return tuple(NameRecord(name) for name in tags)


def polity(polity_id: str, validity: Validity = ALWAYS) -> Polity:
    """A firm polity whose level comes from its id."""
    level = PolityLevel(polity_id.split(".")[0])
    return Polity(
        polity_id, level, names(f"{polity_id}.name"), Boundary.FIRM, validity=validity
    )


def catalog(*links: Membership, **validities: Validity) -> PolityCatalog:
    """A catalog of one land, two regions and two provinces."""
    ids = [
        "land.saskantinon",
        "land.komikol",
        "region.kahila_lands",
        "province.kahilaqor",
        "province.east_komikols",
    ]
    entries = {
        key: polity(key, validities.get(key.split(".")[1], ALWAYS)) for key in ids
    }
    return PolityCatalog(entries, links)


class TestRefLayerDef:
    """LayerDef rules for the ref and refs kinds."""

    def test_valid(self) -> None:
        """Ref and refs layers carry a catalog and nothing else."""
        assert POLITY.catalog == "polities"
        assert CLAIMS.aggregate is Aggregate.UNION

    @pytest.mark.parametrize(
        ("kwargs", "message"),
        [
            ({}, "needs a catalog"),
            ({"catalog": "Polities"}, "needs a catalog"),
            ({"catalog": "polities", "unit": Unit.M}, "no unit, range or values"),
            (
                {"catalog": "polities", "value_range": (0.0, 1.0)},
                "no unit, range or values",
            ),
            ({"catalog": "polities", "values": ("a",)}, "no unit, range or values"),
        ],
    )
    def test_bad_ref(self, kwargs: dict[str, object], message: str) -> None:
        """A ref layer needs a catalog and has no unit, range or values."""
        with pytest.raises(ValueError, match=message):
            LayerDef(
                "polity",
                Category.POLITICAL,
                ValueKind.REF,
                Aggregate.MODE,
                **kwargs,  # type: ignore[arg-type]
            )

    def test_wrong_aggregate(self) -> None:
        """Refs layers aggregate by union only."""
        with pytest.raises(ValueError, match="must be one of union"):
            LayerDef(
                "claims",
                Category.POLITICAL,
                ValueKind.REFS,
                Aggregate.MODE,
                catalog="polities",
            )

    def test_catalog_on_enum(self) -> None:
        """Only ref and refs layers have a catalog."""
        with pytest.raises(ValueError, match="only ref and refs"):
            LayerDef(
                "landform",
                Category.GEOGRAPHIC,
                ValueKind.ENUM,
                Aggregate.MODE,
                values=("hills",),
                catalog="polities",
            )

    def test_ref_values(self) -> None:
        """A ref value is an id or "none"."""
        assert POLITY.check_value("province.kahilaqor") == "province.kahilaqor"
        assert POLITY.check_value(NONE) == NONE

    @pytest.mark.parametrize("value", ["kahilaqor", 3, ["province.kahilaqor"]])
    def test_bad_ref_values(self, value: object) -> None:
        """Anything else is rejected."""
        with pytest.raises(ValueError, match="polities id or 'none'"):
            POLITY.check_value(value)

    def test_refs_values(self) -> None:
        """A refs value is a list of ids, stored as a tuple; empty is allowed."""
        assert CLAIMS.check_value(["region.a", "region.b"]) == ("region.a", "region.b")
        assert CLAIMS.check_value([]) == ()

    @pytest.mark.parametrize(
        ("value", "message"),
        [
            ("region.a", "list of polities ids"),
            (["region.a", "none"], "not a tag"),
            (["region.a", "region.a"], "unique"),
        ],
    )
    def test_bad_refs_values(self, value: object, message: str) -> None:
        """Refs values must be lists of unique ids."""
        with pytest.raises(ValueError, match=message):
            CLAIMS.check_value(value)


class TestNames:
    """Name records over time."""

    def test_valid(self) -> None:
        """Consecutive names are fine."""
        check_names(
            (
                NameRecord("province.a.name", Validity(valid_to=500)),
                NameRecord("province.a.later_name", Validity(valid_from=500)),
            )
        )

    def test_bad_tag(self) -> None:
        """A name is a tag."""
        with pytest.raises(ValueError, match="not a tag"):
            NameRecord("Kahilaqor")

    def test_empty(self) -> None:
        """At least one name is needed."""
        with pytest.raises(ValueError, match="at least one name"):
            check_names(())

    def test_overlap(self) -> None:
        """Names may not overlap in time."""
        with pytest.raises(
            ValueError, match=r"name 2 \(valid_from 400\) overlaps name 1"
        ):
            check_names(
                (
                    NameRecord("province.a.name", Validity(valid_to=500)),
                    NameRecord("province.a.later_name", Validity(valid_from=400)),
                )
            )


class TestPolity:
    """Polity entries."""

    def test_valid(self) -> None:
        """A region with a title."""
        entry = Polity(
            "region.fatunik_dominion",
            PolityLevel.REGION,
            names("region.fatunik_dominion.name"),
            Boundary.FIRM,
            title="polity_title.dominion",
        )
        assert entry.validity == ALWAYS

    @pytest.mark.parametrize(
        ("kwargs", "message"),
        [
            ({"id": "kahilaqor"}, "not a tag"),
            ({"id": "region.kahilaqor"}, "must start with its level, 'province'"),
            ({"title": "Dominion"}, "not a tag"),
            ({"names": ()}, "polity province.kahilaqor: at least one name"),
        ],
    )
    def test_invalid(self, kwargs: dict[str, object], message: str) -> None:
        """Ids, titles and names are checked."""
        fields: dict[str, object] = {
            "id": "province.kahilaqor",
            "level": PolityLevel.PROVINCE,
            "names": names("province.kahilaqor.name"),
            "boundary": Boundary.FIRM,
        }
        fields.update(kwargs)
        with pytest.raises(ValueError, match=message):
            Polity(**fields)  # type: ignore[arg-type]

    def test_membership_tags(self) -> None:
        """Membership ends are tags."""
        with pytest.raises(ValueError, match="not a tag"):
            Membership("kahilaqor", "region.kahila_lands")


class TestPolityCatalog:
    """Catalog checks on membership links."""

    def test_valid(self) -> None:
        """A province may join a region, then a land; regions join lands."""
        links = (
            Membership(
                "province.kahilaqor", "region.kahila_lands", Validity(valid_to=1000)
            ),
            Membership(
                "province.kahilaqor", "region.kahila_lands", Validity(valid_from=1000)
            ),
            Membership("region.kahila_lands", "land.saskantinon"),
            Membership("province.east_komikols", "land.komikol"),
        )
        result = catalog(*links)
        assert len(result.parents_of("province.kahilaqor")) == 2
        assert not result.parents_of("land.komikol")

    def test_empty(self) -> None:
        """The default catalog is empty."""
        assert not PolityCatalog().polities

    def test_frozen(self) -> None:
        """The polity mapping cannot be changed."""
        with pytest.raises(TypeError):
            catalog().polities["x"] = polity("land.x")  # type: ignore[index]

    def test_key_mismatch(self) -> None:
        """Keys match ids."""
        with pytest.raises(ValueError, match="does not match"):
            PolityCatalog({"land.other": polity("land.komikol")})

    @pytest.mark.parametrize(
        ("link", "message"),
        [
            (
                Membership("province.nowhere", "land.komikol"),
                "membership 1: unknown polity province.nowhere",
            ),
            (
                Membership("province.kahilaqor", "region.nowhere"),
                "unknown polity region.nowhere",
            ),
            (
                Membership("region.kahila_lands", "province.kahilaqor"),
                "a region cannot be a member of a province",
            ),
            (
                Membership("land.komikol", "land.saskantinon"),
                "a land cannot be a member of a land",
            ),
            (
                Membership("province.kahilaqor", "province.east_komikols"),
                "a province cannot be a member of a province",
            ),
        ],
    )
    def test_bad_link(self, link: Membership, message: str) -> None:
        """Links name known polities and allowed levels."""
        with pytest.raises(ValueError, match=message):
            catalog(link)

    def test_link_outside_polity(self) -> None:
        """A link lies within both polities' validity."""
        link = Membership("province.kahilaqor", "region.kahila_lands")
        with pytest.raises(ValueError, match=r"lies outside region.kahila_lands"):
            catalog(link, kahila_lands=Validity(valid_to=2000))
        inside = Membership(
            "province.kahilaqor", "region.kahila_lands", Validity(100, 200)
        )
        assert catalog(inside, kahilaqor=Validity(valid_from=100)).memberships

    def test_same_pair_overlap(self) -> None:
        """The same pair may not overlap itself."""
        first = Membership(
            "province.kahilaqor", "region.kahila_lands", Validity(valid_to=1000)
        )
        second = Membership(
            "province.kahilaqor", "region.kahila_lands", Validity(valid_from=900)
        )
        with pytest.raises(ValueError, match="membership 2: .* overlaps membership 1"):
            catalog(first, second)


class TestDistrict:
    """District entries."""

    def test_valid(self) -> None:
        """A loose, unofficial hinterland."""
        district = District(
            "district.test_hinterland",
            names("district.test_hinterland.name"),
            "district_kind.hinterland",
            official=False,
            boundary=Boundary.LOOSE,
        )
        assert district.validity == ALWAYS

    @pytest.mark.parametrize(
        ("kwargs", "message"),
        [
            ({"id": "region.hinterland"}, "must start with 'district'"),
            ({"kind": "hinterland"}, "not a tag"),
            ({"names": ()}, "district district.a: at least one name"),
        ],
    )
    def test_invalid(self, kwargs: dict[str, object], message: str) -> None:
        """Ids, kinds and names are checked."""
        fields: dict[str, object] = {
            "id": "district.a",
            "names": names("district.a.name"),
            "kind": "district_kind.cultural",
            "official": True,
            "boundary": Boundary.FIRM,
        }
        fields.update(kwargs)
        with pytest.raises(ValueError, match=message):
            District(**fields)  # type: ignore[arg-type]


class TestDatasetCatalogs:
    """Dataset holds polities and districts."""

    SPEC = GridSpec("L0", 40.0)
    EXTENT = Extent(-100.0, -100.0, 100.0, 100.0)
    DISTRICT = District(
        "district.a", names("district.a.name"), "district_kind.x", True, Boundary.FIRM
    )

    def test_defaults(self) -> None:
        """Both catalogs default to empty."""
        dataset = Dataset(self.SPEC, self.EXTENT, {}, {})
        assert not dataset.polities.polities
        assert not dataset.districts

    def test_districts_frozen(self) -> None:
        """The district mapping cannot be changed."""
        dataset = Dataset(
            self.SPEC, self.EXTENT, {}, {}, districts={"district.a": self.DISTRICT}
        )
        with pytest.raises(TypeError):
            dataset.districts["district.b"] = self.DISTRICT  # type: ignore[index]

    def test_district_key_mismatch(self) -> None:
        """District keys match ids."""
        with pytest.raises(ValueError, match="district key"):
            Dataset(
                self.SPEC, self.EXTENT, {}, {}, districts={"district.b": self.DISTRICT}
            )


@pytest.mark.parametrize(
    ("child", "parent"),
    [
        ("zone.krunkinotto", "land.saskantinon"),
        ("province.kahilaqor", "zone.krunkinotto"),
        ("region.kahila_lands", "zone.krunkinotto"),
    ],
)
def test_zone_stands_alone(child: str, parent: str) -> None:
    """DD-017 D1: a zone is never a member of anything, nor has members."""
    polities = {key: polity(key) for key in (child, parent)}
    with pytest.raises(ValueError, match="cannot be a member of"):
        PolityCatalog(polities, (Membership(child, parent),))
