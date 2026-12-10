import Link from "next/link";
import { Suspense } from "react";

import { RubricStatus } from "@/components/reviewer/RubricStatus";
import { Container } from "@/components/ui/Container";
import { Skeleton, SkeletonGroup } from "@/components/ui/Skeleton";
import { formatShortDate } from "@/lib/format";

import { getRole } from "../data";
import { RoleTabs } from "../RoleTabs";

function Breadcrumb({ title }: { title?: string }) {
  return (
    <p className="type-ui-small text-ink-muted">
      <Link href="/roles" className="hover:text-accent">
        Roles
      </Link>
      {title ? (
        <>
          <span aria-hidden className="px-2">
            /
          </span>
          {title}
        </>
      ) : null}
    </p>
  );
}

async function RoleHeader({ params }: { params: LayoutProps<"/roles/[roleId]">["params"] }) {
  const { roleId } = await params;
  const { role, error } = await getRole(roleId);
  const title = role?.title ?? "Role";
  return (
    <>
      <Breadcrumb title={title} />
      <div className="flex flex-col gap-1.5">
        <h1 className="type-display-l text-ink">{title}</h1>
        {role ? (
          <p className="flex items-center gap-3 type-ui-small text-ink-muted">
            <RubricStatus status={role.status} version={null} />
            <span aria-hidden className="text-line">
              |
            </span>
            Created {formatShortDate(role.created_at)}
          </p>
        ) : (
          <p role="alert" className="type-ui-body text-decline">
            {error.message}
          </p>
        )}
      </div>
      <RoleTabs roleId={roleId} />
      <div aria-hidden className="h-px bg-line" />
    </>
  );
}

export default function RoleLayout({ children, params }: LayoutProps<"/roles/[roleId]">) {
  return (
    <>
      <Container className="flex flex-col gap-3 pt-10">
        <Suspense
          fallback={
            <SkeletonGroup label="Loading role" className="flex flex-col gap-3">
              <Breadcrumb />
              <Skeleton className="h-11 w-96" />
              <Skeleton className="h-5 w-28" />
              <div className="flex gap-8 pt-5 pb-3.5">
                <Skeleton className="h-5 w-14" />
                <Skeleton className="h-5 w-24" />
                <Skeleton className="h-5 w-24" />
              </div>
              <div aria-hidden className="h-px bg-line" />
            </SkeletonGroup>
          }
        >
          <RoleHeader params={params} />
        </Suspense>
      </Container>
      {children}
    </>
  );
}
