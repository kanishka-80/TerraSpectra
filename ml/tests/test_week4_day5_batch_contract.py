import numpy as np
import pytest

from terraspectra_ml.data.patch_dataset import PatchDataset
from terraspectra_ml.data.batch_contract import prepare_patch_batch


def make_dataset(with_labels=True, with_metadata=True):
    patches = np.arange(4 * 2 * 3 * 3, dtype=np.float32).reshape(4, 2, 3, 3)
    labels = np.array([0, 1, 2, 1]) if with_labels else None
    metadata = (
        [{"source_id": "scene-A", "tile": i} for i in range(4)]
        if with_metadata else None
    )
    return PatchDataset(patches, labels=labels, metadata=metadata)


def test_batch_preserves_patch_label_and_metadata_alignment():
    dataset = make_dataset()

    batch = prepare_patch_batch(dataset, [3, 1])

    assert batch["patches"].shape == (2, 2, 3, 3)
    assert batch["patches"].dtype == np.float32
    assert batch["labels"].tolist() == [1, 1]
    assert batch["metadata"] == [
        {"source_id": "scene-A", "tile": 3},
        {"source_id": "scene-A", "tile": 1},
    ]
    assert batch["indices"].tolist() == [3, 1]


def test_batch_without_labels():
    batch = prepare_patch_batch(
        make_dataset(with_labels=False),
        [0, 2],
    )

    assert batch["labels"] is None
    assert len(batch["metadata"]) == 2


def test_batch_without_metadata():
    batch = prepare_patch_batch(
        make_dataset(with_metadata=False),
        [0, 2],
    )

    assert batch["metadata"] is None
    assert batch["patches"].shape[0] == 2


def test_batch_rejects_non_dataset_input():
    with pytest.raises(TypeError, match="PatchDataset"):
        prepare_patch_batch(np.ones((2, 1, 2, 2)), [0])


@pytest.mark.parametrize("indices", [[], np.array([], dtype=int)])
def test_batch_rejects_empty_indices(indices):
    with pytest.raises(ValueError, match="must not be empty"):
        prepare_patch_batch(make_dataset(), indices)


@pytest.mark.parametrize("indices", [[0.5], [True], [[0, 1]]])
def test_batch_rejects_invalid_indices(indices):
    with pytest.raises(ValueError):
        prepare_patch_batch(make_dataset(), indices)


@pytest.mark.parametrize("indices", [[-1], [4], [0, 9]])
def test_batch_rejects_out_of_range_indices(indices):
    with pytest.raises(IndexError, match="outside"):
        prepare_patch_batch(make_dataset(), indices)


def test_batch_rejects_non_finite_selected_patch():
    dataset = make_dataset()
    dataset.patches[2, 0, 0, 0] = np.nan

    with pytest.raises(ValueError, match="invalid values"):
        prepare_patch_batch(dataset, [2])


def test_batch_does_not_include_unselected_invalid_patch():
    dataset = make_dataset()
    dataset.patches[2, 0, 0, 0] = np.nan

    batch = prepare_patch_batch(dataset, [0, 1])

    assert batch["patches"].shape[0] == 2
    assert np.isfinite(batch["patches"]).all()


def test_batch_preserves_requested_order_and_duplicate_indices():
    batch = prepare_patch_batch(make_dataset(), [2, 0, 2])

    assert batch["indices"].tolist() == [2, 0, 2]
    assert [item["tile"] for item in batch["metadata"]] == [2, 0, 2]
