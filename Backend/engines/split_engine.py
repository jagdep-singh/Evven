from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException


def calculate_splits(
    total_amount: Decimal,
    all_members_id: list[UUID],
    split_type: str,
    splits_input: dict[UUID, Decimal] | None = None,
    equal_member_ids: list[UUID] | None = None,
) -> dict[UUID, Decimal]:
    if split_type == "equal":
        if equal_member_ids:
            invalid = set(equal_member_ids) - set(all_members_id)

            if invalid:
                raise HTTPException(
                    status_code=400,
                    detail=f"These users are not group members: {invalid}",
                )

            target_ids = equal_member_ids

        else:
            target_ids = all_members_id

        # Each member has one balance, even if their ID appears twice.
        members = list(dict.fromkeys(target_ids))
        if not members:
            raise HTTPException(status_code=400, detail="No members to split between")

        cents = int(round(total_amount * 100))
        share, remainder = divmod(cents, len(members))
        # Give the last members one extra cent each, preserving selection order.
        cutoff = len(members) - remainder
        return {
            uid: Decimal(share + (index >= cutoff)).scaleb(-2)
            for index, uid in enumerate(members)
        }

    elif split_type == "exact":
        if not splits_input:
            raise HTTPException(
                status_code=400, detail="Splits_input is required for exact split"
            )

        invalid = set(splits_input.keys()) - set(all_members_id)

        if invalid:
            raise HTTPException(
                status_code=400, detail=f"These users are not group members: {invalid}"
            )

        total = sum(splits_input.values())

        if round(total, 2) != round(total_amount, 2):
            raise HTTPException(
                status_code=400,
                detail=f"Exact amounts {total} must sum to {total_amount}",
            )

        return splits_input

    elif split_type == "percentage":
        if not splits_input:
            raise HTTPException(
                status_code=400,
                detail="Splits_input is required for percentage wise split",
            )

        invalid = set(splits_input.keys()) - set(all_members_id)

        if invalid:
            raise HTTPException(
                status_code=400, detail=f"These users are not group members: {invalid}"
            )

        total_pc = sum(splits_input.values())
        if round(total_pc, 2) != Decimal("100"):
            raise HTTPException(
                status_code=400, detail=f"Percentages {total_pc} must sum to 100"
            )

        return {
            uid: round(total_amount * pct / Decimal("100"), 2)
            for uid, pct in splits_input.items()
        }

    else:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid split type '{split_type}'. Must be equal, exact and percentage",
        )
