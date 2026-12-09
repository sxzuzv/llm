"""favorites 테이블

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-28 17:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0003'
down_revision: Union[str, Sequence[str], None] = '0002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('favorites',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('contentid', sa.String(length=20), nullable=False),
    sa.ForeignKeyConstraint(['contentid'], ['places.contentid'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('contentid')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('favorites')
