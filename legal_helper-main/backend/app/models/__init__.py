"""Import all models so that Base.metadata is fully populated."""
from app.models.user import User  # noqa: F401
from app.models.chat import Conversation, Message, Citation  # noqa: F401
from app.models.document import Document  # noqa: F401
from app.models.portal import Portal  # noqa: F401
from app.models.feedback import Feedback  # noqa: F401
from app.models.bookmark import Bookmark  # noqa: F401
from app.models.legal import LegalDomain, LegalInformation  # noqa: F401
