from pages.shared.contracts import AdministrimiService


# sherbimi qe ia ofrojme regjistrimit: a mundet qytetari me dergu formen
class CensusPeriodService(AdministrimiService):

    def is_period_open(self):
        # tash per tash gjithmone hapur
        return True