import CardContainer from "@/components/common/CardContainer";
import PageContainer from "@/components/common/PageContainer";
import PageTitle from "@/components/common/PageTitle";

const SystemStatusPage = ({
    description = "This AMS module shell is ready for future feature implementation.",
    title = "System",
}) => {
    return (
        <PageContainer>
            <CardContainer>
                <PageTitle
                    eyebrow="AMS Module"
                    title={title}
                    subtitle={description}
                />
            </CardContainer>
        </PageContainer>
    );
};

export default SystemStatusPage;
