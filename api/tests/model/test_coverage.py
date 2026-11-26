from sar_sim.model.graph import build_model, unplaced_primitives, unused_primitives

# Used primitives allowed to stay out of the model.
# Placed by Plan 2 (time-domain compression in the Model diagram); the four real-data primitives
# are placed with the Model diagram of the real_data source block.
NOT_YET_PLACED: frozenset[str] = frozenset(
    {
        "pulse_centre_near_range",
        "near_range_sample_index",
        "squint_from_doppler_centroid",
        "look_angle_from_range",
        "replica_lags",
        "replica_correlation",
        "parabolic_azimuth_replica",
        "hyperbolic_azimuth_replica",
    }
)


def test_every_used_primitive_is_placed_or_pending():
    assert set(unplaced_primitives(build_model())) == NOT_YET_PLACED, (
        "A primitive used by a stage must be a node of the equation model: place it in "
        "api/src/sar_sim/model/nodes.py (see the primitive-function skill), and remove it "
        "from NOT_YET_PLACED once placed."
    )


def test_unused_primitives():
    assert unused_primitives() == [
        "inverse_fourier_transform",
        "separable_islr_2d",
        "track_doppler",
    ]
