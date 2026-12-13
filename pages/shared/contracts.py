from abc import ABC, abstractmethod


# qka i ofron Regjistrimi Administrimit
class RegjistrimiService(ABC):

    @abstractmethod
    def find_area(self, south=None, west=None, north=None, east=None):
        pass

    @abstractmethod
    def totals(self):
        pass

    @abstractmethod
    def people_by_city(self):
        pass

    @abstractmethod
    def age_groups(self):
        pass

    @abstractmethod
    def status_counts(self):
        pass

    @abstractmethod
    def household_of(self, user):
        pass


# qka i ofron Administrimi Regjistrimit
class AdministrimiService(ABC):

    @abstractmethod
    def is_period_open(self):
        pass


# secili modul e merr sherbimin e tjetrit veq permes ketyre dy funksioneve
def regjistrimi_service():
    # importi brenda funksionit, qe dy modulet mos me e thirr njeri tjetrin ne rreth
    from pages.logic.regjistrimi.regjistrimi_service import RegjistrimiReader
    return RegjistrimiReader()


def administrimi_service():
    from pages.logic.administrimi.census import CensusPeriodService
    return CensusPeriodService()