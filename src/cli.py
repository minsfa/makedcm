"""CLI 인터페이스 - Techvalley DCM Creator."""

import logging
import sys

import click

from .dcm_creator import DCMCreator

# 로깅 설정
def _setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


@click.group()
def cli():
    """Techvalley DCM Creator - Pavel 검증 기준 준수 XML to DICOM 변환 도구."""
    pass


@cli.command()
@click.argument("xml_file", type=click.Path(exists=True))
@click.argument("raw_file", type=click.Path(exists=True))
@click.argument("output_file", type=click.Path())
@click.option("--validate-only", is_flag=True, help="검증만 수행, DCM 생성 안 함")
@click.option("--skip-validation", is_flag=True, help="Pavel 검증 건너뛰기")
@click.option("--verbose", "-v", is_flag=True, help="상세 로그 출력")
def create(
    xml_file: str,
    raw_file: str,
    output_file: str,
    validate_only: bool,
    skip_validation: bool,
    verbose: bool,
) -> None:
    """XML + RAW → DCM 파일 생성."""
    _setup_logging(verbose)

    click.echo("=" * 80)
    click.echo("Techvalley DCM Creator - Pavel 검증 기준 준수")
    click.echo("=" * 80)

    creator = DCMCreator(validate=not skip_validation)

    if validate_only:
        click.echo("[검증 모드] XML 검증만 수행합니다.")
        try:
            errors, warnings = creator.validate_only(xml_file)
            if errors:
                click.echo("\n❌ 검증 실패:")
                for e in errors:
                    click.echo(f"  - {e.tag}: {e.message}")
                sys.exit(1)
            if warnings:
                click.echo("\n⚠ 경고:")
                for w in warnings:
                    click.echo(f"  - {w.tag}: {w.message}")
            click.echo("\n✅ 검증 통과!")
        except Exception as e:
            click.echo(f"\n❌ 오류: {e}", err=True)
            sys.exit(1)
        return

    try:
        creator.create(xml_file, raw_file, output_file)
        click.echo("")
        click.echo("=" * 80)
        click.echo("✅ DCM 파일 생성 성공!")
        click.echo("=" * 80)
    except Exception as e:
        click.echo(f"\n❌ 오류: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.argument("xml_file", type=click.Path(exists=True))
@click.option("--verbose", "-v", is_flag=True, help="상세 로그 출력")
def validate(xml_file: str, verbose: bool) -> None:
    """XML 파일 Pavel 검증만 수행."""
    _setup_logging(verbose)

    creator = DCMCreator()
    try:
        errors, warnings = creator.validate_only(xml_file)
        if errors:
            click.echo("❌ 검증 실패:\n")
            for e in errors:
                click.echo(f"  {e.tag}: {e.message}")
            sys.exit(1)
        if warnings:
            click.echo("⚠ 경고:\n")
            for w in warnings:
                click.echo(f"  {w.tag}: {w.message}")
        click.echo("✅ 검증 통과!")
    except Exception as e:
        click.echo(f"❌ 오류: {e}", err=True)
        sys.exit(1)


def main() -> None:
    """CLI 진입점."""
    cli()


if __name__ == "__main__":
    main()
