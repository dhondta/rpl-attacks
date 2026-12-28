from core.commands import setup

setup(silent=True)

from .setup import Test1Config, Test2ContikiSetup, TestEBuildingBlocks
from .experiment import Test3Make, Test4Remake, Test5Clean
from .campaign import Test6Prepare, Test7Drop
from .console import Test8Arguments, Test9BackgroundTasks
from .simulation import TestACustomMotes, TestBMaliciousMotes
from .attacks import TestCBlackhole, TestDSelectiveForwarding, TestFDenseNetwork, TestGDioSuppression, TestHFakeRoutes, \
                     TestIInconsistency, TestJDaoFlood, TestKDaoInduction, TestLDropDao, \
                     TestMLocalRepair, TestNWorstParent, TestODaoInconsistency, TestPReplayDio, \
                     TestQSybil, TestRRogueRoot
