"""Import every module's models so Base.metadata is complete (Alembic, tests)."""

from app.modules.categories import models as categories  # noqa: F401
from app.modules.malls import models as malls  # noqa: F401
from app.modules.notifications import models as notifications  # noqa: F401
from app.modules.promotions import models as promotions  # noqa: F401
from app.modules.reviews import models as reviews  # noqa: F401
from app.modules.search import models as search  # noqa: F401
from app.modules.shops import models as shops  # noqa: F401
from app.modules.users import models as users  # noqa: F401
from app.modules.videos import models as videos  # noqa: F401
