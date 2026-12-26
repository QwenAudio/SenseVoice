import torch

def ctc_forced_align(
    log_probs: torch.Tensor,
    targets: torch.Tensor,
    input_lengths: torch.Tensor,
    target_lengths: torch.Tensor,
    blank: int = 0,
    ignore_id: int = -1,
) -> torch.Tensor:
    """Align a CTC label sequence to an emission.

    Args:
        log_probs (Tensor): log probability of CTC emission output.
            Tensor of shape `(B, T, C)`. where `B` is the batch size, `T` is the input length,
            `C` is the number of characters in alphabet including blank.
        targets (Tensor): Target sequence. Tensor of shape `(B, L)`,
            where `L` is the target length.
        input_lengths (Tensor):
            Lengths of the inputs (max value must each be <= `T`). 1-D Tensor of shape `(B,)`.
        target_lengths (Tensor):
            Lengths of the targets. 1-D Tensor of shape `(B,)`.
        blank_id (int, optional): The index of blank symbol in CTC emission. (Default: 0)
        ignore_id (int, optional): The index of ignore symbol in CTC emission. (Default: -1)
    """
    device = log_probs.device
    targets = targets.to(device=device)

    batch_size, input_time_size, _ = log_probs.size()
    if batch_size == 0 or input_time_size == 0:
        return torch.empty((batch_size, input_time_size), device=device, dtype=targets.dtype)

    bsz_indices = torch.arange(batch_size, device=device)
    # Keep lengths on the emission device for masking, gathering, and backtracking.
    mask_lengths = input_lengths.to(device=device, dtype=torch.long).reshape(-1)
    target_lengths = target_lengths.to(device=device, dtype=torch.long).reshape(-1).expand(batch_size)

    # The dense emission lookup also visits padded columns, even for an empty target.
    padding = torch.arange(targets.size(1), device=device) >= target_lengths[:, None]
    targets = targets.masked_fill(padding | (targets == ignore_id), blank)

    _t_a_r_g_e_t_s_ = torch.cat(
        (
            torch.stack((torch.full_like(targets, blank), targets), dim=-1).flatten(start_dim=1),
            torch.full((batch_size, 1), blank, device=device, dtype=targets.dtype),
        ),
        dim=-1,
    )
    gather_targets = _t_a_r_g_e_t_s_.long()
    extended_len = _t_a_r_g_e_t_s_.size(-1)
    diff_labels = torch.zeros((batch_size, extended_len), device=device, dtype=torch.bool)
    if extended_len > 2:
        diff_labels[:, 2:] = _t_a_r_g_e_t_s_[:, 2:] != _t_a_r_g_e_t_s_[:, :-2]

    neg_inf = torch.tensor(float("-inf"), device=device, dtype=log_probs.dtype)
    padding_num = 2
    padded_t = padding_num + extended_len
    best_score = torch.full((batch_size, padded_t), neg_inf, device=device, dtype=log_probs.dtype)
    best_score[:, padding_num + 0] = log_probs[:, 0, blank]
    if extended_len > 1:
        best_score[:, padding_num + 1] = log_probs[bsz_indices, 0, gather_targets[:, 1]]

    # Only store the transition (stay, advance one, or skip a blank).
    # Absolute state indices in path remain int64 even for long targets.
    backpointers = torch.zeros((batch_size, input_time_size, padded_t), device=device, dtype=torch.uint8)

    for t in range(1, input_time_size):
        # Frames past input_lengths must not move that item's score.
        active = t < mask_lengths
        prev = torch.stack(
            (best_score[:, 2:], best_score[:, 1:-1], torch.where(diff_labels, best_score[:, :-2], neg_inf))
        )
        prev_max_value, prev_max_idx = prev.max(dim=0)
        updated = log_probs[:, t].gather(-1, gather_targets) + prev_max_value
        best_score[:, padding_num:] = torch.where(active.unsqueeze(-1), updated, best_score[:, padding_num:])
        backpointers[:, t, padding_num:] = torch.where(
            active.unsqueeze(-1), prev_max_idx, backpointers[:, t, padding_num:]
        )

    l1l2 = best_score.gather(
        -1, torch.stack((padding_num + target_lengths * 2 - 1, padding_num + target_lengths * 2), dim=-1)
    )

    path = torch.zeros((batch_size, input_time_size), device=device, dtype=torch.long)
    end_states = padding_num + target_lengths * 2 - 1 + l1l2.argmax(dim=-1)
    # A scalar input length can be shared by the batch. Empty items stay blank.
    last = (mask_lengths - 1).clamp_min(0)
    path[bsz_indices, last] = torch.where(mask_lengths > 0, end_states, 0)

    for t in range(input_time_size - 1, 0, -1):
        active = t < mask_lengths
        target_indices = path[:, t]
        prev_max_idx = backpointers[bsz_indices, t, target_indices]
        step = target_indices - prev_max_idx
        path[:, t - 1] = torch.where(active, step, path[:, t - 1])

    alignments = _t_a_r_g_e_t_s_.gather(dim=-1, index=(path - padding_num).clamp(min=0))
    return alignments
