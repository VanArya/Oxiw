import Link from "next/link";

type Props = { title: string; description?: string; href?: string; linkLabel?: string };

export function SectionHeading({ title, description, href, linkLabel = "مشاهده همه" }: Props) {
  return (
    <div className="section-heading">
      <div>
        <h2>{title}</h2>
        {description ? <p>{description}</p> : null}
      </div>
      {href ? <Link className="section-link" href={href}>{linkLabel} ←</Link> : null}
    </div>
  );
}
